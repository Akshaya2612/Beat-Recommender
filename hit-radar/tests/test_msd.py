from hitradar.data.msd import lmd_best_midi, match_tracks, msd_index


def test_msd_index_keys_on_title_and_artist():
    index = msd_index([
        ("TRA1", "Hey Jude", "The Beatles"),
        ("TRA2", "Hey Jude", "Wilson Pickett"),
        ("TRA3", "", "Nobody"),  # empty title: not indexed
    ])
    assert index == {"hey jude|the beatles": ["TRA1"], "hey jude|wilson pickett": ["TRA2"]}


def test_match_tracks_returns_every_msd_song_with_the_same_key():
    index = {"hey jude|the beatles": ["TRA1", "TRA9"]}
    rows = [("t1", "Hey Jude", "The Beatles"), ("t2", "Hey Jude", "Other")]
    assert match_tracks(index, rows) == [("t1", "TRA1"), ("t1", "TRA9")]


def test_lmd_best_midi_keeps_highest_score_per_msd_song():
    scores = {
        "TRA1": {"md5a": 0.6, "md5b": 0.8},
        "TRA2": {"md5c": 0.7},
    }
    assert lmd_best_midi(scores) == {"TRA1": ("md5b", 0.8), "TRA2": ("md5c", 0.7)}
