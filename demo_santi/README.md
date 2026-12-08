---
title: Beat Recommender (stage 4)
emoji: 🎧
colorFrom: indigo
colorTo: pink
sdk: gradio
sdk_version: "5.49.1"
python_version: "3.11"
app_file: app.py
pinned: false
---

# Beat Recommender, stage 4 demo (Santi)

`demo/app.py` trained on the merged 1980-2025 catalog (273,676 songs), plus **AudD** recognition in the backend: every clip is
sent to AudD first; if the song it names is in the catalog, that song's own vectors are the query, otherwise the clip is embedded
as before.

The model files live in `assets/` inside this Space repo (`LOCAL_ASSETS=assets`), so no Hub token is needed.
They come from `notebooks/stage4_search_and_recs.ipynb`.

Optional Space secret: `AUDD_API_TOKEN` (without it the app works exactly like `demo/app.py`).
Course project, non-commercial; datasets keep their own licenses. Keep this Space private.
