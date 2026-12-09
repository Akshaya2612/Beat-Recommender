"""Blind listening test: turn notebook 3/4's listening sheet into one page the team can rate, then score it.

    python tools/listening_kit.py make  listening_test.csv  [--songs 12] [--out listening_test.html]
    python tools/listening_kit.py score listening_key.csv   answers/*.csv

`make` keeps each system's #1 match for `--songs` query songs, so every question is: one song, then
three matches labeled A, B and C (a different random order per song; the page never says which system
is which). Raters score each match 1 (nothing alike) to 5 (very similar), then download their answers
as a CSV. The key stays with you.

`score` un-blinds the answers with listening_key.csv: mean rating per system, a 95% interval over
songs, and how often the final blend was rated above frozen MERT.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SPOTIFY_ID = re.compile(r"track[/:]([A-Za-z0-9]{22})")


def track_id(url: str) -> str:
    m = SPOTIFY_ID.search(str(url))
    return m.group(1) if m else ""


def make(sheet_csv, songs=12, out="listening_test.html", seed=11):
    sheet = pd.read_csv(sheet_csv)
    top = sheet[sheet["rank"] == 1].copy()
    queries = top["query_track"].astype(str) + "\u0000" + top["query_artist"].astype(str)
    top["q"] = queries
    complete = top.groupby("q")["system"].nunique()
    keep = complete[complete == 3].index.to_numpy()
    rng = np.random.default_rng(seed)
    keep = rng.choice(keep, size=min(songs, len(keep)), replace=False)
    questions = []
    for q in keep:
        rows = top[top["q"] == q].sort_values("system")
        first = rows.iloc[0]
        questions.append({
            "song": str(first["query_track"]), "artist": str(first["query_artist"]),
            "id": track_id(first["query_url"]),
            "matches": [{"letter": r["system"], "song": str(r["match_track"]), "artist": str(r["match_artist"]),
                         "id": track_id(r["match_url"])} for _, r in rows.iterrows()],
        })
    page = PAGE.replace("__QUESTIONS__", json.dumps(questions, ensure_ascii=False).replace("</", "<\\/"))
    Path(out).write_text(page, encoding="utf-8")
    print(f"wrote {out}: {len(questions)} songs x 3 matches. Send this file to the team; keep listening_key.csv.")
    return questions


def score(key_csv, answer_csvs):
    key = pd.read_csv(key_csv)[["query_track", "query_artist", "system", "method"]]
    answers = pd.concat([pd.read_csv(f) for f in answer_csvs], ignore_index=True)
    a = answers.merge(key, on=["query_track", "query_artist", "system"], how="inner")
    if a.empty:
        sys.exit("no answers matched the key: is it the key from the same run as the sheet?")
    print(f"{answers['rater'].nunique()} raters, {a['query_track'].nunique()} songs, {len(a)} ratings\n")
    per_song = a.groupby(["query_track", "method"])["rating"].mean().unstack()
    rng = np.random.default_rng(0)
    rows = []
    for m in per_song.columns:
        v = per_song[m].dropna().to_numpy()
        boots = [rng.choice(v, len(v)).mean() for _ in range(2000)]
        rows.append({"system": m, "mean rating (1-5)": round(v.mean(), 2),
                     "95% interval": f"{np.percentile(boots, 2.5):.2f}-{np.percentile(boots, 97.5):.2f}"})
    table = pd.DataFrame(rows).sort_values("mean rating (1-5)", ascending=False)
    print(table.to_string(index=False))
    if {"final blend", "MERT frozen"} <= set(per_song.columns):
        d = (per_song["final blend"] - per_song["MERT frozen"]).dropna()
        print(f"\nfinal blend rated higher than frozen MERT on {(d > 0).mean():.0%} of songs "
              f"(lower on {(d < 0).mean():.0%}, tied on {(d == 0).mean():.0%})")
    return table


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blind listening test · Beat Recommender</title>
<style>
:root{--void:#08090a;--carbon:#0f1011;--graphite:#23252a;--fog:#8a8f98;--mist:#d0d6e0;--paper:#fff;--iris:#6366f1;--teal:#02b8cc}
*{box-sizing:border-box}body{margin:0;background:var(--void);color:var(--mist);font:15px/1.55 Inter,system-ui,sans-serif}
main{max-width:860px;margin:0 auto;padding:32px 20px 80px}h1{color:var(--paper);font-weight:510;font-size:32px;letter-spacing:-.02em;margin:0 0 8px}
p{color:var(--fog);margin:0 0 12px}.card{background:var(--carbon);border-radius:12px;box-shadow:inset 0 0 0 1px var(--graphite);padding:18px;margin:18px 0}
.q h2{color:var(--paper);font-size:17px;font-weight:510;margin:0 0 8px}.lbl{font:12px ui-monospace,Menlo,monospace;color:var(--teal);letter-spacing:.04em}
.m{border-top:1px solid var(--graphite);padding-top:12px;margin-top:12px}.row{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}
.row label{display:inline-flex;align-items:center;justify-content:center;min-width:44px;height:36px;border-radius:8px;border:1px solid var(--graphite);cursor:pointer;color:var(--mist)}
.row input{display:none}.row input:checked+span{color:#fff}.row label:has(input:checked){background:var(--iris);border-color:var(--iris)}
iframe{border:0;border-radius:12px;width:100%;height:80px;margin-top:6px}input[type=text]{background:var(--carbon);color:var(--paper);border:1px solid var(--graphite);border-radius:8px;padding:10px 12px;font:inherit;width:100%;max-width:320px}
button{background:linear-gradient(110deg,#01717d,#4f46e5,#6f45c8);color:#fff;border:0;border-radius:10px;padding:12px 18px;font:inherit;font-weight:510;cursor:pointer}
.bar{position:sticky;bottom:0;background:var(--void);padding:12px 0;border-top:1px solid var(--graphite);display:flex;gap:12px;align-items:center;flex-wrap:wrap}
small{color:var(--fog)}
</style></head><body><main>
<h1>Do these sound alike?</h1>
<p>For each song, play it, then play the three matches. Score each match from <b>1</b> (nothing alike) to <b>5</b> (very similar) on how it <i>sounds</i>: the beat, the feel and the instruments. Ignore whether you like it or know the artist.</p>
<p>The matches come from different versions of our model, in a random order. There are no right answers. About 15 minutes; your progress is saved in this browser.</p>
<div class="card"><label class="lbl" for="rater">YOUR NAME</label><br><input id="rater" type="text" placeholder="First name"></div>
<div id="qs"></div>
<div class="bar"><button id="dl">Download my answers</button><small id="left"></small></div>
</main>
<script>
const QUESTIONS = __QUESTIONS__;
const KEY = "beat-listening-v1";
let saved = {};
try { saved = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { saved = {}; }
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch (e) {} };
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const embed = id => id ? `<iframe loading="lazy" allow="encrypted-media" src="https://open.spotify.com/embed/track/${id}"></iframe>` : "<small>(no preview link)</small>";
const qs = document.getElementById("qs");
QUESTIONS.forEach((q, i) => {
  const d = document.createElement("div"); d.className = "card q";
  let h = `<div class="lbl">SONG ${i + 1} OF ${QUESTIONS.length}</div><h2>${esc(q.song)} · ${esc(q.artist)}</h2>${embed(q.id)}`;
  q.matches.forEach(m => {
    const name = `q${i}_${m.letter}`;
    h += `<div class="m"><div class="lbl">MATCH ${m.letter}</div>${embed(m.id)}<div class="row">` +
      [1,2,3,4,5].map(v => `<label><input type="radio" name="${name}" value="${v}" ${saved[name]==v?"checked":""}><span>${v}</span></label>`).join("") +
      `</div></div>`;
  });
  d.innerHTML = h; qs.appendChild(d);
});
const rater = document.getElementById("rater"); rater.value = saved.__rater || "";
rater.addEventListener("input", () => { saved.__rater = rater.value; save(); });
const left = document.getElementById("left");
const total = QUESTIONS.length * 3;
const count = () => { const n = Object.keys(saved).filter(k => k !== "__rater").length; left.textContent = `${n} of ${total} rated`; };
qs.addEventListener("change", e => { if (e.target.name) { saved[e.target.name] = Number(e.target.value); save(); count(); } });
count();
document.getElementById("dl").addEventListener("click", () => {
  const who = (rater.value || "").trim();
  if (!who) { alert("Please add your name at the top first."); rater.focus(); return; }
  const lines = ["rater,query_track,query_artist,system,rating"];
  const q = s => `"${String(s).replace(/"/g, '""')}"`;
  QUESTIONS.forEach((qq, i) => qq.matches.forEach(m => {
    const v = saved[`q${i}_${m.letter}`];
    if (v) lines.push([q(who), q(qq.song), q(qq.artist), m.letter, v].join(","));
  }));
  const blob = new Blob([lines.join("\n") + "\n"], {type: "text/csv"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob);
  a.download = `listening_${who.replace(/[^A-Za-z0-9]+/g, "_")}.csv`; a.click();
});
</script></body></html>
"""


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("sheet")
    m.add_argument("--songs", type=int, default=12)
    m.add_argument("--out", default="listening_test.html")
    s = sub.add_parser("score")
    s.add_argument("key")
    s.add_argument("answers", nargs="+")
    a = p.parse_args()
    if a.cmd == "make":
        make(a.sheet, a.songs, a.out)
    else:
        score(a.key, a.answers)
