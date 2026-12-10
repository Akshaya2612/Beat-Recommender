import pyarrow as pa
import pyarrow.dataset as ds

from hitradar.data.subsets import SUBSETS, coverage, load_subset

EMBEAT = ds.dataset(pa.table({"track_id": ["a", "b", "c", "d", "e"], "x": [1, 2, 3, 4, 5]}))
LYRICS = pa.array(["a", "b", "c"])  # a, b, c have lyrics
MIDI = pa.array(["b", "d"])         # b, d have MIDI


def test_coverage_counts_each_subset():
    c = coverage(EMBEAT, LYRICS, MIDI)
    assert c == {"all": 5, "lyrics": 3, "midi": 2, "both": 1,
                 "lyrics_only": 2, "midi_only": 1, "neither": 1}


def test_load_subset_returns_matching_rows():
    rows = load_subset("both", columns=["track_id"], embeat=EMBEAT,
                       lyric_ids=LYRICS, midi_ids=MIDI).to_table()
    assert rows["track_id"].to_pylist() == ["b"]
    assert load_subset("all", embeat=EMBEAT, lyric_ids=LYRICS, midi_ids=MIDI).count_rows() == 5


def test_unknown_subset_raises():
    try:
        load_subset("nope", embeat=EMBEAT, lyric_ids=LYRICS, midi_ids=MIDI)
    except ValueError:
        return
    raise AssertionError("expected ValueError")
