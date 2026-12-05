# Beat Recommender web app

React + Vite + TypeScript front end for GitHub Pages. It records or uploads a clip, calls the public
`/search` endpoint of the demo Space (`akshayaGPT/beat-recommender`) and shows the songs it finds, with
a Spotify player and an "Add to Spotify" button.

```bash
cd web
npm install
npm run dev          # http://127.0.0.1:5173
npm run lint         # ESLint (type-aware, react-hooks, jsx-a11y) + Prettier check: npm run format:check
npm run typecheck && npm test && npm run build
```

## How it is organized

| Path                                             | Role                                                          |
| ------------------------------------------------ | ------------------------------------------------------------- |
| `src/App.tsx`                                    | Composes the hooks and the two views (studio, results)        |
| `src/hooks/useRecorder.ts`                       | Microphone, 30 s cap, live levels in a ref for the visualizer |
| `src/hooks/useSearch.ts`                         | `useReducer` state machine: idle, searching, success, error   |
| `src/hooks/useSpotify.ts`, `useSpotifyPlayer.ts` | Sign-in and save state; one shared embedded player            |
| `src/lib/searchClient.ts`                        | Lazy-loaded Gradio client call                                |
| `src/lib/parseResults.ts`                        | Turns the Space's HTML answer into typed tracks (tested)      |
| `src/lib/spotify.ts`                             | PKCE sign-in and `PUT /me/library`; no secret in the page     |
| `src/components/`                                | Presentational pieces, each with its own CSS file             |

Animation uses `motion` (the free library, `motion/react` with `LazyMotion`) for view transitions and
card entrances; the ring visualizer is a canvas driven by `requestAnimationFrame`. Both respect
`prefers-reduced-motion`.

## Search switch

Every call to the Space goes through `connect()` in `src/lib/searchClient.ts`, which refuses unless the
build has `VITE_SEARCH_ENABLED=true`. It is off by default, so the deployed site does not reach the
Space. To turn it on, set the repository variable `SEARCH_ENABLED` to `true` (Settings > Secrets and
variables > Actions > Variables) and re-run the workflow; locally, put it in `web/.env.local`.

## Known limits

- **The Space returns HTML, not JSON.** `parseResults.ts` reads that HTML. If the Space's markup
  changes, the test fails. A JSON endpoint on the Space would remove this dependency.
- **ZeroGPU quota.** Anonymous visitors share a small daily GPU quota; when it runs out the app shows
  the Space's error message.
- **Add to Spotify** needs `VITE_SPOTIFY_CLIENT_ID` (a public Client ID, PKCE, no secret). Create an
  app at developer.spotify.com, add the redirect URIs `http://127.0.0.1:5173/` and
  `https://thiago-whatever.github.io/hit-radar/`, and put the ID in `web/.env.local` and in the
  repository variable `SPOTIFY_CLIENT_ID`. Without it, each song only gets an "Open in Spotify" link.
  Apps in Spotify's development mode only work for users added in the dashboard.

## Deploy

`.github/workflows/web.yml` checks every change under `web/` and, on `main`, publishes to GitHub Pages.
In the repository settings, set Pages > Source to **GitHub Actions** once.
