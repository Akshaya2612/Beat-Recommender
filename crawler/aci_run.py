#!/usr/bin/env python3
"""Entry point for the Azure Container Instances job.

The container mounts an Azure file share at WORK_DIR (default /mnt/work):
  - code and tracks.parquet live there
  - state.db is checkpointed there every 5 minutes, so a restarted container
    resumes where the last one stopped

SQLite itself runs on the container's local disk (/tmp), because SQLite and
network file shares don't get along. Previews and manifest.parquet go to
Azure Blob via AZURE_STORAGE_CONNECTION_STRING.
"""
import argparse
import asyncio
import logging
import os
import shutil
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crawler  # noqa: E402

WORK = os.environ.get("WORK_DIR", "/mnt/work")
LOCAL_DB = os.environ.get("LOCAL_DB", "/tmp/state.db")
EVERY = int(os.environ.get("CHECKPOINT_SECONDS", "300"))


def checkpoint(local_db, work_dir):
    """Snapshot SQLite on local disk, then copy the finished file to the share.
    (SQLite must never open a file on the network share itself.)"""
    snap = local_db + ".snapshot"
    src, dst = sqlite3.connect(local_db), sqlite3.connect(snap)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    tmp = os.path.join(work_dir, "state.db.tmp")
    shutil.copyfile(snap, tmp)
    os.replace(tmp, os.path.join(work_dir, "state.db"))
    logging.info("checkpoint saved")


def safe_checkpoint(local_db, work_dir):
    try:
        checkpoint(local_db, work_dir)
    except Exception as e:  # noqa: BLE001 - a failed save must never stop the crawl
        logging.warning("checkpoint failed (crawl continues): %r", e)


def reconcile_with_blob(db_path, tracks_path):
    """Mark tracks whose preview is already in Blob as done, so a restart
    without a checkpoint doesn't redo finished work."""
    if not os.environ.get("AZURE_STORAGE_CONNECTION_STRING"):
        return
    store = crawler.make_store(None)
    have = {
        b.name[len("previews/"):-len(".mp3")]
        for b in store.cc.list_blobs(name_starts_with="previews/")
        if b.name.endswith(".mp3")
    }
    db = crawler.open_db(db_path)
    crawler.load_tracks(db, tracks_path)
    db.executemany(
        "UPDATE tracks SET status='done', blob_path='previews/' || track_id || '.mp3' "
        "WHERE track_id=? AND status!='done'",
        [(t,) for t in have],
    )
    db.commit()
    logging.info("found %d previews already in storage; status now %s", len(have), crawler.counts(db))
    db.close()


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    saved = os.path.join(WORK, "state.db")
    if os.path.exists(saved) and not os.path.exists(LOCAL_DB):
        shutil.copy(saved, LOCAL_DB)
        logging.info("resuming from saved checkpoint")
    logging.getLogger("azure").setLevel(logging.WARNING)  # no per-request log blocks

    args = argparse.Namespace(
        tracks=os.path.join(WORK, "tracks.parquet"),
        db=LOCAL_DB,
        local_dir=os.path.join(WORK, "out"),  # only used if no Azure connection string
        workers=int(os.environ.get("WORKERS", "12")),
        api_rate=float(os.environ.get("API_RATE", "8")),
        cdn_rate=float(os.environ.get("CDN_RATE", "8")),
        max_attempts=3,
        contact=os.environ.get("CONTACT", "student project"),
    )
    reconcile_with_blob(LOCAL_DB, args.tracks)

    async def run():
        stop = asyncio.Event()

        async def checkpointer():
            while not stop.is_set():
                try:
                    await asyncio.wait_for(stop.wait(), timeout=EVERY)
                except asyncio.TimeoutError:
                    pass
                await asyncio.to_thread(safe_checkpoint, LOCAL_DB, WORK)

        task = asyncio.create_task(checkpointer())
        try:
            await crawler.cmd_run(args)
        finally:
            stop.set()
            await task

    asyncio.run(run())


if __name__ == "__main__":
    main()
