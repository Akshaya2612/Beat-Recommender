# Deck review: "Sound alike, heard alike?" as one story

Everything here is a proposal for the hit-radar deck. Nothing has been pushed to hit-radar yet.

- **`deck-preview.pdf`**: all 21 slides as they render (20 in the talk, plus Obstacles as a backup).
  Open this one first.
- **`../../tools/patches/hit-radar-deck-story.patch`**: the change itself, three commits on top of hit-radar
  `main` (59ccae3). It applies cleanly and passes format, lint, typecheck, tests and build. No slide overflows
  at 1440×900 or 1280×720.
- **`../../notebooks/heard_alike.ipynb`**: the new analysis behind slide 16. Read the section on it below.

## The storyline (read only the slide titles)

| # | Slide | Title |
|---|---|---|
| 1–4 | Title, hook, question, process | Do songs that sound alike get heard alike? Part 1: measure "sounds alike". Part 2: check attention |
| 5 | Data | Embeat knows how popular 45 million songs are, but not how they sound |
| 6 | Exploratory analysis | What the data told us to watch out for (each finding comes with a "So:" decision) |
| 7 | What metadata can do | Nine summary numbers hint that sound matters little, but can't tell what sounds alike |
| 8 | Part 1 · Our own dataset | So we collected the audio: 30-second previews of 273,676 songs (the popular-end trade-off is said out loud) |
| 9 | Pipeline | unchanged |
| 10 | Part 1 · MERT | A pretrained music model maps the sound, but it breaks through a phone speaker (8%) |
| 11 | Part 1 · Training | We trained a small head on pairs of slices. It learned tempo, not sound. |
| 12 | Part 1 · Results | The fix worked: genre agreement up, and tempo back as a tie-breaker |
| 13 | Part 1 · Methods | Six ways we could have fooled ourselves, and the method that checked each |
| 14 | Part 1 · Put together | Part 1's answer: from a few seconds of audio to ten songs that sound alike |
| 15 | Try it | Three things to play, each one a finding (Blank Space; 1985 pop then 2023 pop; an unheard song) |
| 16 | Part 2 · **new** direct test | Sounding like a hit doesn't get you heard like one |
| 17 | Part 2 · **new** hit sound | There is a hit sound. It's faint, it moves with the decade, and it isn't tempo. |
| 18 | Part 2 · All of Embeat | Across 1.5M songs, that sound separates hits from the rest. Inside the top 5%, much less. |
| 19 | Part 2 · Our catalog | At the top, a better ear adds nothing: our audio adds 0.01, the artist 0.12 |
| 20 | Conclusions | Sounding like a hit doesn't get you heard, not even next to your own hit. |
| 21 | Backup | Obstacles |

**Slide 17's numbers** come from the hit EDA we already ran (`notebooks/runs/stage4_hit_eda_executed.ipynb`,
section 5, Cohen's d heatmap):
- Tempo: d = 0.05.
- Louder hits: +0.19.
- Speechiness: −0.54 in the 1980s, −0.01 by the 2010s.
- Artist popularity: 0.82, and 1.03 since 2010.

**Slide 18's within-artist line** is from Santiago's notebook 09. Within an artist, the more popular songs are
louder, more energetic and more danceable. The heard-alike run adds that this is a weak effect: 71% of a hit's
closest-sounding same-artist songs still aren't hits.

## For the review with Santiago

- Titles on his slides changed (17–19 and Conclusions), and his two hit slides swapped order. All of Embeat now
  comes before our catalog.
- Process slide: "Answer" now jumps to the direct test.
- If the talk runs long, the pipeline slide (9) is the easiest to move to backup.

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

**What it means:**
- Sounding alike goes with being heard alike only weakly, a little more than sharing a genre and decade.
- Even an artist's own songs that sound like their hit mostly aren't hits. That's the Blank Space moment, now with
  a number.
- What the sound carries most is the decade, and for pop more than the genre label itself.

These numbers are in `stats.ts` (`heardAlike`). Slide 16, the Try-it slide and Conclusions read them from there.

**Listen first.** Slide 16 names three hits and an "unheard twin" for each, from the notebook's example list:
- Nonsense → You Know.
- Kill Bill → Magic or Medicine
- Flowers → Barely on My Mind

Listen to each pair before the talk, and swap any that don't hold up (`unheardTwins` in `stats.ts`).

**Demo picks for 1985 vs 2023 pop** (all 10 sound-alikes in their own decade):
- 1980s: *Great Southern Land* (ICEHOUSE), *Il suffira d'un signe* (Jean-Jacques Goldman).
- 2020s: *AUTOMÁTICO* (Maria Becerra), *Sesso debole* (Elisa).
- The demo also shows same-artist songs and uses AudD, so try each one once.

## Applying it to hit-radar (after the review)

```bash
cd ~/hit-radar && git fetch origin && git checkout -B deck-story origin/main
git am ~/Beat-Recommender/tools/patches/hit-radar-deck-story.patch
git push -u origin deck-story && gh pr create --fill --base main
```

This replaces the earlier `hit-radar-methods-and-fixes.patch`. Its commit is the first of the three in here.
