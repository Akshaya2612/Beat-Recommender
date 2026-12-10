import pandas as pd

from hitradar.data.midi import build_links, match_level, parse_spotify_ids


def test_parse_spotify_ids_handles_missing_and_multiple():
    assert parse_spotify_ids(None) == []
    assert parse_spotify_ids("2igGFYaMxruaPcKxHM1ybq") == ["2igGFYaMxruaPcKxHM1ybq"]
    assert parse_spotify_ids("[2igGFYaMxruaPcKxHM1ybq, 6wMKlzDEzmpUKLi3k65anF]") == [
        "2igGFYaMxruaPcKxHM1ybq", "6wMKlzDEzmpUKLi3k65anF"]


def test_match_level_requires_title_and_artist():
    assert match_level("Hey Jude", "The Beatles", "Hey Jude", "The Beatles") == "title+artist"
    assert match_level("Welcome Home", "Coheed And Cambria", "Welcome Home", "First to Eleven") == "id only"


def test_build_links_keeps_only_known_track_ids():
    csv = pd.DataFrame({
        "md5": ["a", "b"],
        "title": ["T1", "T2"],
        "artist": ["A1", "A2"],
        "audio_text_matches_sid": ["2igGFYaMxruaPcKxHM1ybq", "9999999999999999999999"],
        "audio_text_matches_score": [0.7, 0.6],
    })
    links = build_links(csv, {"2igGFYaMxruaPcKxHM1ybq"})
    assert list(links["track_id"]) == ["2igGFYaMxruaPcKxHM1ybq"]
    assert list(links["md5"]) == ["a"]
