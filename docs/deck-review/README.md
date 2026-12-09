# Deck review: "Sound alike, heard alike?" as one story

Everything here is a proposal for the hit-radar deck. Nothing has been pushed to hit-radar yet.

- **`deck-preview.pdf`**: all 21 slides as they render (20 in the talk, plus Obstacles as a backup).
  Open this one first.
- **`../../tools/patches/hit-radar-deck-story.patch`**: the change itself, two commits on top of hit-radar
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
| 16 | Part 2 · **new** direct test | Are songs that sound alike heard alike? (its title follows the notebook's result) |
| 17 | Part 2 · **new** hit sound | There is a hit sound. It's faint, it moves with the decade, and it isn't tempo. |
| 18 | Part 2 · All of Embeat | Across 1.5M songs, that sound separates hits from the rest. Inside the top 5%, much less. |
| 19 | Part 2 · Our catalog | At the top, a better ear adds nothing: our audio adds 0.01, the artist 0.12 |
| 20 | Conclusions | Sounding like a hit gets you in the room. Once you're in, it picks which of your songs, not which artist. |
| 21 | Backup | Obstacles |

**Slide 17's numbers** come from the hit EDA we already ran (`notebooks/runs/stage4_hit_eda_executed.ipynb`,
section 5, Cohen's d heatmap):
- Tempo: d = 0.05.
- Louder hits: +0.19.
- Speechiness: −0.54 in the 1980s, −0.01 by the 2010s.
- Artist popularity: 0.82, and 1.03 since 2010.

**Slide 20's within-artist line** is from Santiago's notebook 09. Within an artist, the more popular songs are
louder, more energetic and more danceable.

## For the review with Santiago

- Titles on his slides changed (17–19 and Conclusions), and his two hit slides swapped order. All of Embeat now
  comes before our catalog.
- Process slide: "Answer" now jumps to the direct test.
- If the talk runs long, the pipeline slide (9) is the easiest to move to backup.

## Slide 16 needs one run of the new notebook

`notebooks/heard_alike.ipynb` doesn't touch the stage 4 notebook, Azure, the model or the Space. It downloads the
demo's files from the private model repo and runs on a free Colab **CPU** in a few minutes. It measures three things:

1. **The direct test.** Does a song's popularity match that of its 10 closest-sounding songs by other artists?
   It compares them with 10 random songs of the same genre and decade, and with random songs.
   - It also asks how many of a hit's sound-alikes sit in the bottom half of their year.
2. **The decade.** Do sound-alikes come from the song's own decade more than random songs of the same genre would?
   It also checks pop songs on their own, and lists 1980s and 2020s pop songs to use in the demo.
3. **The Blank Space test.** Within one artist, are the closest-sounding songs equally popular?

The last cell prints a block starting `export const heardAlike = {`. Send it to Claude, or paste it over the
`heardAlike` block at the end of `web/src/deck/stats.ts`. Slide 16's title, its chart and the Conclusions line
then fill in from it. So does the decade number on the Try-it slide. Until then, slide 16 shows a waiting state,
as in the PDF.

## Applying it to hit-radar (after the review)

```bash
cd ~/hit-radar && git fetch origin && git checkout -B deck-story origin/main
git am ~/Beat-Recommender/tools/patches/hit-radar-deck-story.patch
git push -u origin deck-story && gh pr create --fill --base main
```

This replaces the earlier `hit-radar-methods-and-fixes.patch`. Its commit is the first of the two in here.
