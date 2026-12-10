from hitradar.data.lyrics import build_index, match_key


def test_match_key_requires_title_and_artist():
    assert match_key("Hey Jude", "The Beatles") == "hey jude|the beatles"
    assert match_key("Hey Jude", "") is None
    assert match_key("", "The Beatles") is None


def test_same_title_different_artist_does_not_match():
    assert match_key("Sympathy", "Vampire Weekend") != match_key("Sympathy", "Acoustic Heartstrings")


def test_build_index_keeps_first_occurrence():
    rows = [(0, 5, "Hey Jude", "The Beatles"), (1, 9, "hey jude!", "the beatles")]
    index = build_index(rows)
    assert index == {"hey jude|the beatles": (0, 5)}
