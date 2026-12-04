# Data sources

Datasets are never committed to this repository.

| Source | Used for | License | Access |
|---|---|---|---|
| [embeat_45m_spotify_tracks](https://huggingface.co/datasets/GD-Studio/embeat_45m_spotify_tracks) | Base track table | CC BY-NC 4.0 (non-commercial) | Gated: accept terms on the page and use a Hugging Face token |
| [genius-lyrics-cleaned](https://huggingface.co/datasets/theelderemo/genius-lyrics-cleaned) | Lyrics for matched tracks (title + artist match) | MIT | Public. Derived from the Kaggle dataset [carlosgdcj/genius-song-lyrics-with-language-information](https://www.kaggle.com/datasets/carlosgdcj/genius-song-lyrics-with-language-information). Contains very few songs after 2022 and some snippet-only lyrics. |
| [GigaMIDI](https://huggingface.co/datasets/Metacreation/GigaMIDI) | MIDI files linked to embeat tracks by Spotify ID | CC BY-NC 4.0 (non-commercial, attribution required) | Gated: accept terms on the page and use a Hugging Face token. Links use the metadata CSV, since the parquet files have their Spotify ID column empty. |
| [Million Song Dataset](http://millionsongdataset.com/) (metadata) and [Lakh MIDI Dataset](https://colinraffel.com/projects/lmd/) (matched MIDI) | MIDI files linked to embeat tracks by normalized title and artist, via the MSD song | LMD: CC BY 4.0. MSD: check its terms before publishing | Public download, about 2.2 GB. Links are fuzzy: about 95% looked right in a 200-link check. |

Citation required for GigaMIDI: Lee, K. J. M., Ens, J., Adkins, S., Sarmento, P., Barthet, M., & Pasquier, P. (2025). *The GigaMIDI Dataset with Features for Expressive Music Performance Detection.* Transactions of the International Society for Music Information Retrieval (TISMIR), 8(1), 1–19. https://transactions.ismir.net/articles/10.5334/tismir.203

Citations for the MSD links: Bertin-Mahieux, T., Ellis, D. P. W., Whitman, B., & Lamere, P. (2011). The Million Song Dataset. *ISMIR 2011*. Raffel, C. (2016). *Learning-Based Methods for Comparing Sequences, with Applications to Audio-to-MIDI Alignment and Matching*. PhD thesis, Columbia University (Lakh MIDI Dataset).
