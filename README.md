# Turbo Racing 3D

3D arcade racer: 3 laps, 3 AI opponents, 4 cars, nitro, leaderboard.

**Play (after enabling GitHub Pages):** https://muhammadriaz9850.github.io/Turbo-Racing-/

## Layout
- `docs/` web frontend (HTML, CSS, JavaScript, Three.js)
- `backend/` Python server and leaderboard API (no dependencies)
- `desktop/` original Python + Ursina version

## Run locally (frontend + backend)
    py backend/server.py
Open http://localhost:8000

## Publish the link
Repo **Settings → Pages → Deploy from a branch → `main` / `docs` → Save**.
On GitHub Pages there is no backend, so best times stay in each player's browser.

## Online leaderboard (optional)
Deploy this repo on Render (New → Blueprint, uses `render.yaml`), then put the service URL
in `docs/config.js`. Free hosts may reset the score file on restart.

## Controls
W/S drive, A/D steer, Space brake, Shift nitro, Esc pause. Touch buttons on phones.
