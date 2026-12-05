"""Label song lyrics with an LLM (Anthropic API). Optional: needs `pip install -e ".[llm]"` and ANTHROPIC_API_KEY.

Same schema as notebooks/assets/llm_lyrics_pilot.json (the 48-song pilot labelled by hand with Claude).

    from hitradar.llm_lyrics import annotate
    labels = annotate(df_with_lyrics, limit=100)      # DataFrame: track_id + the label columns, cached in data/processed/

Lyrics are copyrighted text and are sent to a third-party API: check the project's terms (non-commercial research) before running it at scale.
"""

import json
import re

import pandas as pd

from hitradar.config import repo_path

MODEL = "claude-haiku-5-5"          # cheapest current model; the task is simple classification
THEMES = ["love", "heartbreak", "party/flex", "struggle/resilience", "nostalgia", "sex", "violence/dark",
          "religion/spiritual", "freedom/travel", "identity/self", "social-commentary", "mental-health", "other"]
SYSTEM = f"""You label song lyrics. Reply with ONE JSON object and nothing else:
{{"language": "<ISO 639-1>", "mood": -1|0|1, "motivational": 0|1|2, "themes": [up to 2 of {THEMES}],
 "explicit_lyrics": true|false, "workout_fit": 0|1|2|3}}
mood: -1 negative, 0 mixed/neutral, 1 positive (from the words only). motivational: how much it encourages effort or perseverance.
explicit_lyrics: profanity, slurs or sexual content. workout_fit: 3 = upbeat/empowering, 0 = slow, sad or devotional. Do not quote the lyrics."""
KEYS = ["language", "mood", "motivational", "themes", "explicit_lyrics", "workout_fit"]


def clip(lyrics: str, max_chars: int = 1500) -> str:
    """Drop [Verse 1]-style headers and cut to max_chars (about 400 tokens): enough for mood and theme, and keeps the cost down."""
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", " ", lyrics))[:max_chars].strip()


def parse(text: str) -> dict | None:
    """First JSON object in the reply, validated; None if the model did not follow the schema."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    if not all(k in d for k in KEYS) or d["mood"] not in (-1, 0, 1) or d["workout_fit"] not in (0, 1, 2, 3):
        return None
    d["themes"] = [t for t in d["themes"] if t in THEMES][:2]
    return d


def estimate_tokens(lyrics: pd.Series, max_chars: int = 1500) -> int:
    """Rough input tokens (4 characters per token) for labelling every row, system prompt included."""
    return int(sum(min(len(clip(x, max_chars)), max_chars) for x in lyrics) / 4 + len(lyrics) * len(SYSTEM) / 4)


def annotate(df: pd.DataFrame, client=None, model: str = MODEL, limit: int | None = None) -> pd.DataFrame:
    """Label df.lyrics (needs track_id, lyrics). Results are cached by track_id in data/processed/llm_lyrics.parquet."""
    if client is None:
        import anthropic                      # lazy: the rest of the package does not need it
        client = anthropic.Anthropic()
    path = repo_path("data/processed/llm_lyrics.parquet")
    done = pd.read_parquet(path) if path.exists() else pd.DataFrame(columns=["track_id"] + KEYS)
    todo = df[~df.track_id.isin(done.track_id)].head(limit)
    rows = []
    for tid, text in zip(todo.track_id, todo.lyrics):
        reply = client.messages.create(model=model, max_tokens=150, system=SYSTEM,
                                       messages=[{"role": "user", "content": clip(text)}])
        d = parse(reply.content[0].text)
        if d:
            rows.append({"track_id": tid, **{k: d[k] for k in KEYS}})
    out = pd.concat([done, pd.DataFrame(rows)], ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path)
    return out[out.track_id.isin(df.track_id)]
