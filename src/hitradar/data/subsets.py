"""Split embeat tracks by which extra data they have: lyrics and/or MIDI.

Subsets (each is a set of embeat rows):
    all         every embeat track
    lyrics      has lyrics (with or without MIDI)
    midi        has MIDI (with or without lyrics)
    both        has lyrics and MIDI
    lyrics_only has lyrics, no MIDI
    midi_only   has MIDI, no lyrics
    neither     has neither

Nothing is copied. load_subset() returns a lazy pyarrow Scanner; join lyrics or
MIDI on track_id when you need their columns.

Example:
    from hitradar.data.subsets import load_subset, coverage

    print(coverage())
    table = load_subset("both", columns=["track_id", "track_name"]).to_table()

Run:  python -m hitradar.data.subsets   (prints the counts)
"""

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds

from hitradar.data.load import load_embeat, load_lyrics, load_midi_matches

SUBSETS = ("all", "lyrics", "midi", "both", "lyrics_only", "midi_only", "neither")


def _id_set(table: pa.Table) -> pa.Array:
    return table["track_id"].combine_chunks()


def _expressions(lyric_ids: pa.Array, midi_ids: pa.Array) -> dict:
    """Subset name -> pyarrow filter expression on embeat's track_id (None = no filter)."""
    has_l = pc.field("track_id").isin(lyric_ids)
    has_m = pc.field("track_id").isin(midi_ids)
    return {
        "all": None,
        "lyrics": has_l,
        "midi": has_m,
        "both": has_l & has_m,
        "lyrics_only": has_l & ~has_m,
        "midi_only": has_m & ~has_l,
        "neither": ~has_l & ~has_m,
    }


def _ids(lyric_ids, midi_ids):
    if lyric_ids is None:
        lyric_ids = _id_set(load_lyrics(columns=["track_id"]))
    if midi_ids is None:
        midi_ids = _id_set(load_midi_matches(columns=["track_id"]))
    return lyric_ids, midi_ids


def coverage(embeat: ds.Dataset | None = None, lyric_ids=None, midi_ids=None) -> dict[str, int]:
    """Row count for every subset. Scans embeat once per subset (lazy, no full load)."""
    embeat = embeat or load_embeat()
    exprs = _expressions(*_ids(lyric_ids, midi_ids))
    return {name: embeat.count_rows(filter=expr) for name, expr in exprs.items()}


def load_subset(name: str, columns: list[str] | None = None,
                embeat: ds.Dataset | None = None, lyric_ids=None, midi_ids=None) -> ds.Scanner:
    """Lazy scanner over one subset of embeat rows. Use .to_table(), .to_batches(), or
    ds.write_dataset(scanner.to_reader(), path) to ingest it."""
    if name not in SUBSETS:
        raise ValueError(f"Unknown subset {name!r}. Choose from: {', '.join(SUBSETS)}")
    embeat = embeat or load_embeat()
    expr = _expressions(*_ids(lyric_ids, midi_ids))[name]
    return embeat.scanner(columns=columns, filter=expr)


def main() -> None:
    counts = coverage()
    total = counts["all"]
    print(f"{'subset':<12}{'rows':>14}{'share':>9}")
    for name in SUBSETS:
        print(f"{name:<12}{counts[name]:>14,}{counts[name] / total:>9.2%}")


if __name__ == "__main__":
    main()
