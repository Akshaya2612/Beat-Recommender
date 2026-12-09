import importlib.util
from pathlib import Path

import pandas as pd

spec = importlib.util.spec_from_file_location("kit", Path(__file__).resolve().parents[1] / "tools" / "listening_kit.py")
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)


def _sheet(tmp_path, n=20):
    rows, key = [], []
    methods = ["MERT frozen", "head v1", "final blend"]
    for q in range(n):
        letters = ["A", "B", "C"] if q % 2 else ["C", "A", "B"]
        for letter, m in zip(letters, methods):
            key.append({"query_track": f"Song {q}", "query_artist": f"Artist {q}", "system": letter, "method": m})
            for r in range(1, 6):
                rows.append({"query_track": f"Song {q}", "query_artist": f"Artist {q}",
                             "query_url": f"https://open.spotify.com/track/{'Q' * 21}{q % 10}",
                             "system": letter, "rank": r, "match_track": f"M{q}{letter}{r}",
                             "match_artist": "X", "match_url": f"https://open.spotify.com/track/{'M' * 21}{r}",
                             "rating": ""})
    pd.DataFrame(rows).to_csv(tmp_path / "listening_test.csv", index=False)
    pd.DataFrame(key).to_csv(tmp_path / "listening_key.csv", index=False)
    return key


def test_make_and_score(tmp_path, capsys):
    key = _sheet(tmp_path)
    qs = kit.make(tmp_path / "listening_test.csv", songs=12, out=tmp_path / "t.html")
    page = (tmp_path / "t.html").read_text()
    assert len(qs) == 12 and all(len(q["matches"]) == 3 for q in qs)
    assert "MERT frozen" not in page and "final blend" not in page          # blind
    assert "open.spotify.com/embed/track/" in page
    # two raters: the final blend always gets 4, frozen MERT 2, head v1 3
    method_of = {(k["query_track"], k["system"]): k["method"] for k in key}
    score_of = {"final blend": 4, "head v1": 3, "MERT frozen": 2}
    for rater in ("ana", "bo"):
        rows = [{"rater": rater, "query_track": q["song"], "query_artist": q["artist"], "system": m["letter"],
                 "rating": score_of[method_of[(q["song"], m["letter"])]]} for q in qs for m in q["matches"]]
        pd.DataFrame(rows).to_csv(tmp_path / f"{rater}.csv", index=False)
    table = kit.score(tmp_path / "listening_key.csv", [tmp_path / "ana.csv", tmp_path / "bo.csv"])
    assert table.iloc[0]["system"] == "final blend" and table.iloc[0]["mean rating (1-5)"] == 4.0
    assert "rated higher than frozen MERT on 100% of songs" in capsys.readouterr().out
