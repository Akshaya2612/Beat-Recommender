# Deck preview: the merged deck

Static build of the merged presentation: Santiago's setup slides (1–13) and Akshaya's Part 1 and Part 2
(14–24), plus two backup slides. The source is `deck/web` on `main` (the hit-radar website at 1aaaf3a plus the
merge commit, also in `tools/patches/hit-radar-deck-merged.patch`). Built with base `/Beat-Recommender/`, so
GitHub Pages serves it from this branch.

- Presentation: https://akshaya2612.github.io/Beat-Recommender/presentation
- Built files only. To rebuild: in `deck/web`, run
  `VITE_SEARCH_ENABLED=true npx vite build --base /Beat-Recommender/`, copy `dist/index.html` to
  `dist/404.html`, and commit the contents of `dist/` here.
