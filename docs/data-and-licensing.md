# Data provenance and what can be shared

*General guidance for a class project, not legal advice.*

| Item | Source | License / status | Share publicly? |
|---|---|---|---|
| Track metadata | Embeat 45M (Hugging Face, gated) | CC BY-NC; derived from a Spotify metadata scrape that Spotify disputes | With attribution, non-commercial, and a note on provenance |
| 30-second previews | Deezer public API | Copyrighted by rights holders; Deezer serves them for in-app preview | **No.** Keep them in private storage, never in git or a public dataset |
| MERT / CLAP vectors | Computed by us from the previews | Derived numeric features, not audio | Generally acceptable for research, non-commercial |
| Trained head, FAISS index | Ours | Ours | Yes (private repo recommended while the course runs) |
| Code | Ours | Ours | Yes |

## If we publish a dataset

Follow the "recipe, not audio" convention used by research datasets such as MusicCaps:
publish a **gated, non-commercial** Hugging Face dataset with

- `manifest.parquet` (track ids, ISRCs, metadata, genre buckets),
- the embedding files,
- evaluation and robustness results,
- a link to this repo, whose crawler rebuilds the audio from the ids.

## In the write-up

State that previews were fetched only for coursework, that no audio is redistributed, and
that the metadata is non-commercial and comes from a scrape whose collection Spotify disputes.
