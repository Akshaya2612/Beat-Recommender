import pytest

from hitradar.data.normalize import normalize_text


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Hey Jude", "hey jude"),
        ("Déjà Vu", "deja vu"),
        ("Song Name (Remastered 2011)", "song name"),
        ("Track [Explicit]", "track"),
        ("Blinding Lights feat. The Weeknd", "blinding lights"),
        ("Don't Stop", "don t stop"),
        ("", ""),
        (None, ""),
    ],
)
def test_normalize_text(raw, expected):
    assert normalize_text(raw) == expected
