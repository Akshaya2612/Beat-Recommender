"""Listening-test answers from the website, stored in a private Hugging Face dataset.

The website's /listening page calls the Space's hidden `/rate` endpoint with one JSON string:
    {"rater": "Ana", "test": "live", "ratings": [{"song": ..., "artist": ..., "letter": "A", "rating": 4}, ...]}
Each submission becomes one file, answers/<time>-<name>-<id>.json, in the dataset RATINGS_REPO.

Space settings: variable RATINGS_REPO (e.g. akshayaGPT/beat-listening, a private dataset) and secret
RATINGS_TOKEN (a write token). Without RATINGS_REPO the endpoint answers "not set up" and stores nothing.
"""
import json
import os
import re
import time
import uuid

MAX_BYTES, MAX_ROWS = 20_000, 200


def clean_name(s):
    return re.sub(r"\s+", " ", re.sub(r"[^\w .'-]", "", str(s), flags=re.UNICODE)).strip()[:40]


def save_ratings(payload: str) -> str:
    repo = os.environ.get("RATINGS_REPO", "").strip()
    if not repo:
        return "error: ratings are not set up on this Space (RATINGS_REPO)"
    if not isinstance(payload, str) or len(payload.encode()) > MAX_BYTES:
        return "error: answers missing or too large"
    try:
        data = json.loads(payload)
    except ValueError:
        return "error: answers are not valid JSON"
    rater = clean_name(data.get("rater", ""))
    if not rater:
        return "error: please add your name"
    rows = []
    for r in (data.get("ratings") or [])[:MAX_ROWS]:
        try:
            v = int(r.get("rating"))
        except (TypeError, ValueError, AttributeError):
            continue
        letter = str(r.get("letter", "")).strip().upper()[:1]
        if 1 <= v <= 5 and letter in ("A", "B", "C"):
            rows.append({"song": str(r.get("song", ""))[:200], "artist": str(r.get("artist", ""))[:200],
                         "letter": letter, "rating": v})
    if not rows:
        return "error: no ratings to save"
    from huggingface_hub import HfApi
    api = HfApi(token=os.environ.get("RATINGS_TOKEN") or os.environ.get("HF_TOKEN"))
    slug = re.sub(r"[^A-Za-z0-9]+", "_", rater).strip("_") or "rater"
    path = f"answers/{time.strftime('%Y%m%d-%H%M%S')}-{slug}-{uuid.uuid4().hex[:6]}.json"
    body = {"rater": rater, "test": clean_name(data.get("test", "live")) or "live",
            "saved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ratings": rows}
    api.create_repo(repo, repo_type="dataset", private=True, exist_ok=True)   # first answer creates it
    api.upload_file(path_or_fileobj=json.dumps(body, ensure_ascii=False, indent=1).encode(),
                    path_in_repo=path, repo_id=repo, repo_type="dataset",
                    commit_message=f"listening answers from {rater}")
    return f"saved {len(rows)} ratings"


def add_rate_endpoint(gr):
    """Call inside `with gr.Blocks()`: an invisible button whose click is the /rate API."""
    with gr.Row(visible=False):
        payload = gr.Textbox(label="payload")
        result = gr.Textbox(label="result")
        btn = gr.Button("rate")
    btn.click(save_ratings, inputs=payload, outputs=result, api_name="rate")
