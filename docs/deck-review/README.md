# Deck review: Santi's deck + Akshaya's story, merged

Nothing here has been pushed to hit-radar. This is the proposal to review together.

- **`deck-merged-preview.pdf`**: all 26 slides as they render (24 in the talk, 2 backup). Open this first.
- **`../../tools/patches/hit-radar-deck-merged.patch`**: one commit on top of hit-radar `main` as of
  **1aaaf3a** (Santi's PR #24, "Rework presentation deck"). It applies cleanly and passes format, lint,
  typecheck, tests and build. No slide overflows at 1440×900 or 1280×720.
- **`../../notebooks/heard_alike.ipynb`**: the analysis behind Part 2's direct test (already run, results below).

## How the two decks were combined

**Santi's deck is the setup.** His opening, data, Azure, copyright, crawl and exploratory slides are kept as he
made them, with three small edits:
- The two-questions slide gets one line: Part 1 answers the first question, Part 2 the second, and the ending
  joins them.
- Data and Augment get titles that lead into the audio.
- MERT keeps his catalog map and gets the "it breaks through a phone" framing.

**Akshaya's story is the payoff.** Part 1 runs from the model to the demo, then Part 2 and Conclusions.

| # | Slide | Title |
|---|---|---|
| 1 | Title | Beat Recommender (Santi's) |
| 2 | Two questions | We asked two questions. *New line: Part 1 answers the first, Part 2 the second; the ending joins them* |
| 3 | Data | Embeat knows how popular 45 million songs are, but not how they sound |
| 4 | Augment | Embeat says what a song is. We added how it sounds. *(lede: the popular-end trade-off, checked in Part 2)* |
| 5–7 | Azure, copyright, crawl | Santi's, unchanged |
| 8–12 | Exploratory analysis | Santi's, unchanged: popularity snapshot, trends, Latin, hits per decade, words |
| 13 | What metadata can do | Nine summary numbers hint that sound matters little, but can't tell what sounds alike |
| 14 | Part 1 · MERT | A pretrained model maps the sound, but breaks through a phone |
| 15 | Part 1 · Training | We trained a small head on pairs of slices. It learned tempo, not sound. |
| 16 | Part 1 · Results | The fix worked: genre agreement up, and tempo back as a tie-breaker |
| 17 | Part 1 · Methods | Six ways we could have fooled ourselves, and the method that checked each |
| 18 | Part 1 · Put together | Part 1's answer: from a few seconds of audio to ten songs that sound alike |
| 19 | Try it | Three things to play, each one a finding |
| 20 | Part 2 · Direct test | Sounding like a hit doesn't get you heard like one |
| 21 | Part 2 · Hit sound | There is a hit sound. It's faint, it moves with the decade, and it isn't tempo. |
| 22 | Part 2 · All of Embeat | Across 1.5M songs, that sound separates hits from the rest. Inside the top 5%, much less. |
| 23 | Part 2 · Our catalog | At the top, a better ear adds nothing: our audio adds 0.01, the artist 0.12 |
| 24 | Conclusions | Not the sound, and not only the name (assumed vs measured: 88%, 71%, 53% vs 27%) |
| 25–26 | Backup | The full pipeline, Obstacles |

**Fixes carried over:**
- Genre agreement is 0.32 → 0.48 everywhere. Santi's Conclusions still said 0.22.
- The demo slide says "with each song's BPM", not popularity.
- The training-pairs bar is labelled for songs that have a degraded copy.
- The Conclusions footnote cites Salganik, Dodds and Watts (2006) and Interiano et al. (2018). Rights stay on
  Santi's /use-of-this-project page.

**Time:** 24 slides in the talk. If it runs long, the easiest slides to move to backup are:
- Words in hits (12)
- The crawl in numbers (7), whose point is already on the Azure slide
- Methods (17), which can be skipped quickly as a "how we checked ourselves" reference

## What the heard-alike run found (Colab, 2026-12-08, 29,997 random catalog songs)

| Check | Result |
|---|---|
| Popularity of a song vs its 10 sound-alikes by other artists (Spearman) | **0.12** (95% CI 0.11–0.13). Same genre + decade: 0.06. Random: 0.00 |
| Hits with 3+ of their 10 sound-alikes in the bottom half of their year | **88%** (same genre + decade: 92%) |
| A hit's sound-alikes that are hits too | 14% (same genre + decade 12%, base rate 10.5%) |
| Sound-alikes from the song's own decade | **57%** (same genre, any decade: 31%; random: 26%) |
| Pop songs: sound-alikes from the same decade / also pop | **53% / 26%** |
| Same artist: popularity vs its 2 closest-sounding songs by that artist | 0.24 (2 random songs by that artist: 0.18) |
| A hit's 2 closest-sounding same-artist songs that are not hits | **71%** |

Slide 20, Try it and Conclusions read these numbers from `heardAlike` in `stats.ts`. Slide 21's numbers come from
the hit EDA (`notebooks/runs/stage4_hit_eda_executed.ipynb`, section 5):
- Tempo: d = 0.05.
- Speechiness: −0.54 in the 1980s, −0.01 by the 2010s.
- Artist popularity: 0.82.

**Listen first.** Slide 20 names three hits and an "unheard twin" for each:
- Nonsense → You Know.
- Kill Bill → Magic or Medicine
- Flowers → Barely on My Mind

Swap any pair that doesn't hold up (`unheardTwins` in `stats.ts`).

**Demo picks for 1985 vs 2023 pop:**
- 1980s: *Great Southern Land* (ICEHOUSE).
- 2020s: *AUTOMÁTICO* (Maria Becerra).
- Try each once in the demo beforehand.

## Applying it to hit-radar (after the review)

```bash
cd ~/hit-radar && git fetch origin && git checkout -B deck-merged origin/main
git am ~/Beat-Recommender/tools/patches/hit-radar-deck-merged.patch
git push -u origin deck-merged && gh pr create --fill --base main
```

If `main` has moved past 1aaaf3a and `git am` stops, run `git am --abort` and ask Claude to rebuild the patch.
