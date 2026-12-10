from types import SimpleNamespace

import pandas as pd

from hitradar import llm_lyrics as L


def test_parse_valid_and_invalid():
    ok = '```json\n{"language":"en","mood":1,"motivational":2,"themes":["love","nope"],"explicit_lyrics":false,"workout_fit":3}\n```'
    d = L.parse(ok)
    assert d["themes"] == ["love"] and d["workout_fit"] == 3
    assert L.parse("sorry, I cannot") is None
    assert L.parse('{"language":"en","mood":5,"motivational":0,"themes":[],"explicit_lyrics":false,"workout_fit":1}') is None


def test_clip_and_annotate(tmp_path, monkeypatch):
    assert L.clip("[Verse 1]\nhello\n\nworld") == "hello world"
    monkeypatch.setattr(L, "repo_path", lambda p: tmp_path / p)
    reply = SimpleNamespace(content=[SimpleNamespace(text='{"language":"en","mood":0,"motivational":1,"themes":["love"],"explicit_lyrics":false,"workout_fit":2}')])
    calls = []
    client = SimpleNamespace(messages=SimpleNamespace(create=lambda **k: calls.append(k) or reply))
    df = pd.DataFrame({"track_id": ["a", "b"], "lyrics": ["la la", "na na"]})
    assert len(L.annotate(df, client)) == 2 and len(calls) == 2
    L.annotate(df, client)          # cached: no new calls
    assert len(calls) == 2
