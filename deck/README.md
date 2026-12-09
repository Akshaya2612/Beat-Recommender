# The presentation deck (merged)

This is the website from Santiago's hit-radar repo, with the merged deck: his setup slides (1–13) and
Akshaya's Part 1 and Part 2 (14–24), plus two backup slides. It's a copy for review, taken from hit-radar
`main` at 1aaaf3a plus two commits (the same change as `tools/patches/hit-radar-deck-merged.patch`).
The live deck stays in hit-radar; once the team agrees, apply the patch there (see `docs/deck-review/README.md`).

Not running it? `docs/deck-review/deck-merged-preview.pdf` shows every slide.

## View it on your laptop

Needs Node 20 or newer.

```bash
cd ~/Beat-Recommender && git pull
cd deck/web && npm ci
npm run dev
```

Open http://localhost:5173/presentation and use the arrow keys or Space. Esc goes back to the demo page.

## Who presents what

| Slides | Presenter |
|---|---|
| 1–7 | Santiago |
| 8–9 | Presenter 2 |
| 10–11 | Presenter 3 |
| 12–13 | Presenter 4 |
| 14–24 | Akshaya (Part 1, demo, Part 2, closing) |
| 25–26 | Backup, only for questions |

## Where things are

- Slide order: `src/deck/slides/index.ts`
- Every number on the slides: `src/deck/stats.ts` (`heardAlike` is from `notebooks/heard_alike.ipynb`)
- The unheard twins on slide 20: `unheardTwins` in `src/deck/stats.ts`. Listen first and swap any that don't hold up.
