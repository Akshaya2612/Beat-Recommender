#!/usr/bin/env python3
"""Resumable Deezer preview crawler.

For each track: look up the ISRC on Deezer's public API, download the 30-second
preview right away (the preview URLs are signed and expire after a few hours),
and store it as previews/<spotify_track_id>.mp3 in Azure Blob Storage (or a
local folder). Progress lives in a SQLite file, so the crawler can be stopped
and restarted at any time and it picks up where it left off.

    python crawler.py run    --tracks tracks.parquet --db state.db
    python crawler.py status --db state.db
    python crawler.py export --tracks tracks.parquet --db state.db

Storage: if AZURE_STORAGE_CONNECTION_STRING is set, files go to the container
named by AZURE_CONTAINER (default "deezer"); otherwise to --local-dir.
"""
import argparse
import asyncio
import io
import logging
import os
import signal
import sqlite3
import time

import httpx
import polars as pl

API = os.environ.get("DEEZER_API_BASE", "https://api.deezer.com") + "/track/isrc:{}"
QUOTA_CODE = 4        # Deezer: "Quota limit exceeded"
NOT_FOUND_CODE = 800  # Deezer: "no data"
MIN_MP3_BYTES = 10_000

log = logging.getLogger("crawler")


# ---------------------------------------------------------------- rate limit
CDN_PAUSE = 5.0   # first pause (s) after a CDN 429; doubles on each repeat, at most 120 s


class RateLimiter:
    """Token bucket with a shared cooldown (used when Deezer says 'quota')."""

    def __init__(self, rate: float, burst: int):
        self.rate, self.burst = rate, burst
        self.tokens, self.t = float(burst), time.monotonic()
        self.blocked_until = 0.0
        self.lock = asyncio.Lock()

    def cooldown(self, seconds: float):
        self.blocked_until = max(self.blocked_until, time.monotonic() + seconds)
        self.tokens = 0.0

    async def acquire(self):
        async with self.lock:
            while True:
                now = time.monotonic()
                if now < self.blocked_until:
                    await asyncio.sleep(self.blocked_until - now)
                    continue
                self.tokens = min(self.burst, self.tokens + (now - self.t) * self.rate)
                self.t = now
                if self.tokens >= 1:
                    self.tokens -= 1
                    return
                await asyncio.sleep((1 - self.tokens) / self.rate)


# ------------------------------------------------------------------- storage
class LocalStore:
    def __init__(self, root):
        self.root = root

    async def put(self, name: str, data: bytes):
        path = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".part"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)

    def describe(self):
        return f"local folder {os.path.abspath(self.root)}"


class BlobStore:
    def __init__(self, conn_str, container):
        from azure.storage.blob import BlobServiceClient

        svc = BlobServiceClient.from_connection_string(conn_str)
        self.cc = svc.get_container_client(container)
        if not self.cc.exists():
            self.cc.create_container()
        self.container = container

    async def put(self, name: str, data: bytes):
        await asyncio.to_thread(self.cc.upload_blob, name, data, overwrite=True)

    def describe(self):
        return f"Azure Blob container '{self.container}'"


def make_store(local_dir):
    conn = os.environ.get("AZURE_STORAGE_CONNECTION_STRING")
    if conn:
        return BlobStore(conn, os.environ.get("AZURE_CONTAINER", "deezer"))
    return LocalStore(local_dir)


# ------------------------------------------------------------------ state db
SCHEMA = """
CREATE TABLE IF NOT EXISTS tracks (
    track_id   TEXT PRIMARY KEY,
    isrc       TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'pending',  -- pending|done|no_match|no_preview|error|failed
    attempts   INTEGER NOT NULL DEFAULT 0,
    deezer_id  INTEGER,
    deezer_bpm REAL,
    blob_path  TEXT,
    bytes      INTEGER,
    error      TEXT,
    updated_at REAL
);
CREATE INDEX IF NOT EXISTS idx_status ON tracks(status);
"""


def open_db(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(SCHEMA)
    return db


def load_tracks(db, tracks_path):
    df = pl.read_parquet(tracks_path, columns=["track_id", "isrc"])
    before = db.execute("SELECT COUNT(*) FROM tracks").fetchone()[0]
    db.executemany(
        "INSERT OR IGNORE INTO tracks(track_id, isrc) VALUES (?, ?)", df.iter_rows()
    )
    db.commit()
    after = db.execute("SELECT COUNT(*) FROM tracks").fetchone()[0]
    if after > before:
        log.info("queued %d new tracks (total %d)", after - before, after)


def update(db, track_id, **cols):
    cols["updated_at"] = time.time()
    sets = ", ".join(f"{k}=?" for k in cols)
    db.execute(f"UPDATE tracks SET {sets} WHERE track_id=?", (*cols.values(), track_id))
    db.commit()


def counts(db):
    return dict(db.execute("SELECT status, COUNT(*) FROM tracks GROUP BY status"))


# ------------------------------------------------------------------- crawler
class Crawler:
    def __init__(self, db, store, client, api_rate, cdn_rate, max_attempts):
        self.db, self.store, self.client = db, store, client
        self.api = RateLimiter(api_rate, burst=max(1, int(api_rate)))
        self.cdn = RateLimiter(cdn_rate, burst=max(1, int(cdn_rate)))
        self.max_attempts = max_attempts
        self.stop = asyncio.Event()
        self.done_since_report = 0
        self.cdn_slowdowns = 0

    async def lookup(self, isrc):
        """Returns (status, payload). Retries quota/5xx internally."""
        for _ in range(20):
            await self.api.acquire()
            r = await self.client.get(API.format(isrc))
            if r.status_code == 429 or r.status_code >= 500:
                self.api.cooldown(10)
                continue
            r.raise_for_status()
            j = r.json()
            err = j.get("error") if isinstance(j, dict) else None
            if err:
                code = err.get("code")
                if code == QUOTA_CODE:
                    log.warning("quota hit, pausing 6s")
                    self.api.cooldown(6)
                    continue
                if code == NOT_FOUND_CODE:
                    return "no_match", None
                raise RuntimeError(f"deezer error {err}")
            return "ok", j
        raise RuntimeError("gave up after repeated quota/5xx responses")

    async def download(self, url, tries=8):
        """Preview MP3 from Deezer's CDN. A 429 (too many requests) or 5xx pauses ALL downloads,
        honouring Retry-After when given and backing off further on repeats, then retries the same
        URL. Before, a 429 counted as a failed attempt and the song was only retried on a later run."""
        for k in range(tries):
            await self.cdn.acquire()
            r = await self.client.get(url)
            if r.status_code == 429 or r.status_code >= 500:
                try:
                    wait = float(r.headers.get("Retry-After", ""))
                except ValueError:
                    wait = 0.0
                wait = max(wait, min(120.0, CDN_PAUSE * 2 ** k))
                if k == 0:
                    log.info("CDN said %s, pausing downloads %.0fs", r.status_code, wait)
                self.cdn.cooldown(wait)
                self.cdn_slowdowns += 1
                continue
            r.raise_for_status()
            return r
        raise RuntimeError(f"CDN kept answering {r.status_code} after {tries} tries")

    async def process(self, track_id, isrc, attempts):
        try:
            status, j = await self.lookup(isrc)
            if status == "no_match":
                update(self.db, track_id, status="no_match", attempts=attempts + 1)
                return
            meta = dict(deezer_id=j.get("id"), deezer_bpm=j.get("bpm") or None)
            preview = j.get("preview")
            if not preview:
                update(self.db, track_id, status="no_preview", attempts=attempts + 1, **meta)
                return

            r = await self.download(preview)
            if len(r.content) < MIN_MP3_BYTES:
                raise RuntimeError(f"preview too small ({len(r.content)} bytes)")

            path = f"previews/{track_id}.mp3"
            await self.store.put(path, r.content)
            update(self.db, track_id, status="done", attempts=attempts + 1,
                   blob_path=path, bytes=len(r.content), error=None, **meta)
            self.done_since_report += 1
        except Exception as e:  # noqa: BLE001 - log and move on, retried next run
            n = attempts + 1
            update(self.db, track_id, attempts=n, error=str(e)[:500],
                   status="failed" if n >= self.max_attempts else "error")
            log.warning("%s (%s) attempt %d: %s", track_id, isrc, n, e)

    async def worker(self, q):
        while not self.stop.is_set():
            try:
                row = q.get_nowait()
            except asyncio.QueueEmpty:
                return
            await self.process(*row)

    async def reporter(self, every=60):
        t0 = time.monotonic()
        while not self.stop.is_set():
            try:
                await asyncio.wait_for(self.stop.wait(), timeout=every)
            except asyncio.TimeoutError:
                pass
            rate = self.done_since_report / max(1e-9, time.monotonic() - t0)
            slow, self.cdn_slowdowns = self.cdn_slowdowns, 0
            self.done_since_report, t0 = 0, time.monotonic()
            log.info("progress %s | %.1f previews/s | CDN pauses %d", counts(self.db), rate, slow)

    async def run(self, workers, retry_pause=60):
        rep = asyncio.create_task(self.reporter())
        for rnd in range(self.max_attempts):
            # round 1: everything not finished; later rounds: songs that hit an error in this run
            rows = self.db.execute(
                "SELECT track_id, isrc, attempts FROM tracks "
                "WHERE status IN ('pending','error') ORDER BY rowid"
            ).fetchall()
            if not rows:
                break
            if rnd:
                log.info("retrying %d tracks that hit an error, after a %ds pause", len(rows), retry_pause)
                await asyncio.sleep(retry_pause)
            else:
                log.info("%d tracks to do, writing to %s", len(rows), self.store.describe())
            q = asyncio.Queue()
            for row in rows:
                q.put_nowait(row)
            await asyncio.gather(*(self.worker(q) for _ in range(workers)))
        self.stop.set()
        await rep


# ------------------------------------------------------------------- commands
async def cmd_run(a):
    logging.getLogger("httpx").setLevel(logging.WARNING)  # skip per-request lines
    logging.getLogger("azure").setLevel(logging.WARNING)
    db = open_db(a.db)
    load_tracks(db, a.tracks)
    # songs that only failed because the CDN said "too many requests" get a fresh start
    n = db.execute("UPDATE tracks SET status='pending', attempts=0, error=NULL "
                   "WHERE status IN ('failed','error') AND error LIKE '%429%'").rowcount
    db.commit()
    if n:
        log.info("retrying %d tracks that had only hit CDN rate limits (429)", n)
    store = make_store(a.local_dir)
    headers = {"User-Agent": f"uw-msis-510-class-project ({a.contact})"}
    limits = httpx.Limits(max_connections=a.workers * 2)
    async with httpx.AsyncClient(headers=headers, timeout=30, limits=limits,
                                 follow_redirects=True) as client:
        c = Crawler(db, store, client, a.api_rate, a.cdn_rate, a.max_attempts)
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, c.stop.set)
        await c.run(a.workers)
    log.info("finished: %s", counts(db))
    await export(db, a.tracks, store)


async def export(db, tracks_path, store):
    # Explicit types: inferring them from the first rows crashes when early
    # rows are NULL (e.g. no errors yet) and later rows have values.
    schema = {"track_id": pl.Utf8, "status": pl.Utf8, "deezer_id": pl.Int64,
              "deezer_bpm": pl.Float64, "blob_path": pl.Utf8, "bytes": pl.Int64, "error": pl.Utf8}
    rows = db.execute(
        "SELECT track_id, status, deezer_id, deezer_bpm, blob_path, bytes, error FROM tracks"
    ).fetchall()
    state = pl.DataFrame(rows, schema=schema, orient="row")
    meta = pl.read_parquet(tracks_path)
    manifest = meta.join(state, on="track_id", how="left")
    buf = io.BytesIO()
    manifest.write_parquet(buf)
    await store.put("manifest.parquet", buf.getvalue())
    log.info("wrote manifest.parquet (%d rows) to %s", manifest.height, store.describe())


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run")
    r.add_argument("--tracks", default="tracks.parquet")
    r.add_argument("--db", default="state.db")
    r.add_argument("--local-dir", default="out")
    r.add_argument("--workers", type=int, default=12)
    r.add_argument("--api-rate", type=float, default=8.0,
                   help="API lookups per second (Deezer allows ~10/s per IP)")
    r.add_argument("--cdn-rate", type=float, default=8.0,
                   help="preview downloads per second")
    r.add_argument("--max-attempts", type=int, default=3)
    r.add_argument("--contact", default="student project")

    s = sub.add_parser("status")
    s.add_argument("--db", default="state.db")

    e = sub.add_parser("export")
    e.add_argument("--tracks", default="tracks.parquet")
    e.add_argument("--db", default="state.db")
    e.add_argument("--local-dir", default="out")

    a = p.parse_args()
    if a.cmd == "run":
        asyncio.run(cmd_run(a))
    elif a.cmd == "status":
        print(counts(open_db(a.db)))
    elif a.cmd == "export":
        asyncio.run(export(open_db(a.db), a.tracks, make_store(a.local_dir)))


if __name__ == "__main__":
    main()
