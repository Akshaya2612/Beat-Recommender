"""Proof of concept: "I want a running playlist, my target is to run at 5:30 min/km" -> a playlist.

    from hitradar.playlist_poc import parse_request, load_candidates, build_playlist
    req = parse_request("I want a running playlist, my target is to run at 5:30 min/km")
    pool = load_candidates(req["cadence"])           # scans the full table once (about 1 min), then cached
    pl = build_playlist(pool, req)

Pipeline: text -> intent (regex here, LLM optional) -> pace to cadence (steps/min) -> tracks whose tempo matches the cadence
(directly, or at half time) -> a warm-up / steady / push arc, with artist and duplicate control.
Only embeat metadata is used. Every number that is a guess is a parameter, not a constant buried in the code.
"""

import json
import re

import numpy as np
import pandas as pd
import pyarrow.compute as pc

from hitradar.analysis import CACHE, COLUMNS, clean, genre_family
from hitradar.data.load import load_embeat

KM_PER_MILE = 1.609344
FAMILY_WORDS = {"pop": "pop", "rock": "rock/indie", "indie": "rock/indie", "hip hop": "hip hop", "hip-hop": "hip hop", "rap": "hip hop",
                "edm": "electronic", "electronic": "electronic", "house": "electronic", "techno": "electronic", "dance": "electronic",
                "latin": "latin", "reggaeton": "latin", "country": "country/folk", "metal": "metal", "r&b": "r&b/soul"}
PACE = re.compile(r"(\d{1,2})(?:\s*[:'.]\s*(\d{2}))?\s*(?:\"|min\w*)?\s*(?:/|per\s+)\s*(km|kilomet\w+|mi\b|mile\w*)", re.I)
DURATION = re.compile(r"(\d+(?:\.\d+)?)\s*(hours?|hrs?|h|minutes?|mins?|min)\b", re.I)
DISTANCE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:k\b|km\b|kilomet\w+)|\b(half[- ]marathon|marathon)\b", re.I)


def parse_request(text: str, default_minutes: float = 45) -> dict:
    """Free text -> {pace, cadence, minutes, families, clean, assumptions}. Regex only; see parse_with_llm for the LLM version."""
    t = text.lower()
    req = {"text": text, "pace": None, "minutes": None, "families": [], "clean": False, "assumptions": []}
    m = PACE.search(t)
    rest = t
    if m:
        pace = int(m.group(1)) + (int(m.group(2)) / 60 if m.group(2) else 0)
        req["pace"] = pace * (1 / KM_PER_MILE if m.group(3).startswith("mi") else 1)     # min/km
        rest = t[:m.start()] + " " + t[m.end():]                                          # do not read "30 min" out of "5:30 min/km"
    d = DISTANCE.search(rest)
    km = None
    if d:
        km = {"half marathon": 21.0975, "half-marathon": 21.0975, "marathon": 42.195}.get((d.group(2) or "").replace("  ", " "), None) or float(d.group(1))
    u = DURATION.search(rest)
    if u:
        req["minutes"] = float(u.group(1)) * (60 if u.group(2).startswith("h") else 1)
    elif km and req["pace"]:
        req["minutes"] = km * req["pace"]
    if req["minutes"] is None:
        req["minutes"] = default_minutes; req["assumptions"].append(f"no duration or distance given: assumed {default_minutes:.0f} min")
    if req["pace"] is None:
        req["assumptions"].append("no pace given: pace_to_cadence() needs one (or pass cadence)")
    req["cadence"] = pace_to_cadence(req["pace"]) if req["pace"] else None
    req["families"] = sorted({v for k, v in FAMILY_WORDS.items() if re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", rest)})
    req["clean"] = bool(re.search(r"no explicit|clean|family[- ]friendly|no swear|no profanity", rest))
    return req


def pace_to_cadence(pace_min_km: float, base: float = 140.0, slope: float = 2.7, lo: float = 150.0, hi: float = 195.0) -> float:
    """Typical running cadence (steps/min) for a pace. A rough linear fit, NOT a measurement: cadence = base + slope * speed(km/h).

    5:30/km is 10.9 km/h, giving about 169 steps/min. Height, leg length and style move this by +-10, so it is a knob:
    pass your own cadence to build_playlist(..., cadence=...) when you know it (a watch or phone reports it).
    """
    return float(np.clip(base + slope * 60 / pace_min_km, lo, hi))


def load_candidates(cadence: float, tol: float = 4, min_popularity: float = 0.35, min_energy: float = 0.55) -> pd.DataFrame:
    """Tracks from the FULL table whose tempo is within `tol` of the cadence directly, or of cadence/2 (half time, e.g. 85 bpm for 170 steps/min).

    Filters pushed down to the parquet scan: energy, popularity, length, speechiness. Cached on disk.
    """
    path = CACHE / f"running_pool_{round(cadence)}_{tol}_{min_popularity}_{min_energy}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    f = pc.field
    direct = (f("tempo") >= round(cadence - tol)) & (f("tempo") <= round(cadence + tol))
    half = (f("tempo") >= round((cadence - tol) / 2)) & (f("tempo") <= round((cadence + tol) / 2))
    expr = (direct | half) & (f("energy") >= min_energy) & (f("popularity") >= min_popularity) & (f("duration") >= 120) & (f("duration") <= 360) & (f("speechiness") <= 0.33)
    df = load_embeat().to_table(columns=COLUMNS, filter=expr).to_pandas()
    df = clean(df)
    df["family"] = genre_family(df.artist_genres)
    df["half_time"] = df.tempo < 120
    bad = df.track_name.str.contains(r"karaoke|tribute|workout|cover|instrumental|originally performed|sped up|slowed|8d audio|nightcore", case=False, regex=True)
    df = df[~bad & ~df.family.isin(["spoken/ambient", "classical"])]
    df["title_key"] = df.track_name.str.lower().str.replace(r"\s*[\(\[\-].*$", "", regex=True).str.strip()      # "Song (From X)" and "Song" are one song
    df = df.sort_values("popularity", ascending=False).drop_duplicates(["title_key", "artist_id"])
    CACHE.mkdir(parents=True, exist_ok=True)
    df.reset_index(drop=True).to_parquet(path)
    return df.reset_index(drop=True)


PHASES = [  # (share of the run, cadence offset in steps/min, target energy): warm-up, steady, push
    (0.10, -6, 0.65), (0.80, 0, 0.78), (0.10, +4, 0.88)]


def build_playlist(pool: pd.DataFrame, req: dict, cadence: float | None = None, phases=PHASES, per_artist: int = 2, half_time_penalty: float = 0.15) -> pd.DataFrame:
    """Greedy slot filling: for each moment of the run pick the unused track closest to that moment's target cadence and energy.

    Score = tempo error + energy error - small bonuses for popularity and valence (upbeat) + a penalty for half-time tracks.
    A track counts for cadence 2*tempo when it is half-time. Stops when the total length reaches req["minutes"].
    """
    cadence = cadence or req["cadence"]
    d = pool.copy()
    d = d[~d.explicit.astype(bool)] if req.get("clean") else d
    if req.get("families"):
        d = d[d.family.isin(req["families"])]
    d["eff"] = np.where(d.half_time, d.tempo * 2, d.tempo).astype(float)
    total = req["minutes"] * 60
    out, used, count, t = [], set(), {}, 0.0
    while t < total and len(d):
        share = t / total
        acc = 0.0
        for frac, off, en in phases:
            acc += frac
            if share <= acc + 1e-9:
                break
        target = cadence + off
        score = (d.eff - target).abs() / 3 + (d.energy - en).abs() * 3 - d.popularity * 0.5 - d.valence * 0.3 + d.half_time * half_time_penalty
        if out:
            score = score + (d.artist_id == out[-1]["artist_id"]) * 5          # no two in a row from one artist
        score = score[d.artist_id.map(count).fillna(0) < per_artist]
        if score.empty:
            break
        i = score.idxmin(); r = d.loc[i]
        out.append({**r.to_dict(), "start_min": t / 60, "target_cadence": target})
        count[r.artist_id] = count.get(r.artist_id, 0) + 1
        t += r.duration; d = d.drop(i)
    return pd.DataFrame(out)


LLM_SYSTEM = """Extract a music-playlist request. Reply with ONE JSON object: {"activity": "run|walk|gym|other", "pace_min_per_km": number|null,
"minutes": number|null, "distance_km": number|null, "families": [any of: pop, rock/indie, hip hop, electronic, latin, country/folk, metal, r&b/soul],
"clean": true|false, "notes": "anything else the user asked for"}. Convert miles to km. Do not invent values the user did not give."""


def parse_with_llm(text: str, client, model: str = "claude-haiku-5-5") -> dict:
    """Same output as parse_request, but read by an LLM (handles 'around five-thirty', 'a half marathon', other languages...).

    Falls back to the regex parser if the reply is not valid JSON. The numbers are validated here, the model only extracts them.
    """
    reply = client.messages.create(model=model, max_tokens=200, system=LLM_SYSTEM, messages=[{"role": "user", "content": text}])
    m = re.search(r"\{.*\}", reply.content[0].text, re.S)
    try:
        j = json.loads(m.group(0))
        pace = j.get("pace_min_per_km")
        if pace is not None and not 2.5 <= float(pace) <= 12:
            raise ValueError("implausible pace")
    except (AttributeError, ValueError, json.JSONDecodeError):
        return parse_request(text)
    req = parse_request("")                                                    # defaults and structure
    req["text"], req["pace"] = text, pace
    minutes = j.get("minutes") or (j.get("distance_km") * pace if j.get("distance_km") and pace else None)
    if minutes:
        req["minutes"] = float(minutes); req["assumptions"] = [a for a in req["assumptions"] if "duration" not in a]
    req["cadence"] = pace_to_cadence(pace) if pace else None
    req["families"] = [f for f in j.get("families", []) if f in set(FAMILY_WORDS.values())]
    req["clean"] = bool(j.get("clean"))
    return req


def self_check() -> None:
    r = parse_request("I want a running playlist, my target is to run at 5:30 min/km")
    assert abs(r["pace"] - 5.5) < 1e-9 and 165 < r["cadence"] < 173 and r["minutes"] == 45 and r["assumptions"]
    r = parse_request("5k at 6:00/km, hip hop, no explicit")
    assert r["minutes"] == 30 and r["families"] == ["hip hop"] and r["clean"]
    r = parse_request("1 hour run, 8:30 per mile")
    assert r["minutes"] == 60 and abs(r["pace"] - 8.5 / KM_PER_MILE) < 1e-9
    assert pace_to_cadence(4.0) > pace_to_cadence(7.0)
    pool = pd.DataFrame({"track_name": list("abcdef"), "artist_id": list("uvwxyz"), "tempo": [170, 168, 85, 172, 171, 169], "energy": [.7, .8, .8, .9, .75, .6],
                         "popularity": [.5] * 6, "valence": [.6] * 6, "duration": [200] * 6, "explicit": [0] * 6, "family": ["pop"] * 6, "half_time": [False, False, True, False, False, False]})
    pl = build_playlist(pool, {"minutes": 10, "cadence": 170.0})
    assert pl.duration.sum() >= 600 and pl.artist_id.is_unique


if __name__ == "__main__":
    self_check(); print("ok")
