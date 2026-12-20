# Profile Automation

This repository builds and refreshes the dark/light `neofetch` profile card, pixel buttons, and Pac-Man contribution graph for `whitsats`.

## Scripts

- `.github/scripts/fetch_stats.py`: Queries GitHub GraphQL API (Python stdlib only) and maintains incremental LOC cache in `cache/loc.json` and summary metrics in `cache/stats.json`.
- `.github/scripts/generate_pixel_assets.py`: Regenerates `assets/hero_dark.svg`, `assets/hero_light.svg`, and the three button SVGs from `assets/bird_sticker.png` and `cache/stats.json`.

## Workflows

- `.github/workflows/profile-card.yml`: Runs daily at `00:30 UTC` (and on script/asset pushes) to refresh uptime and GitHub stats.
- `.github/workflows/pacman.yml`: Runs daily at `00:00 UTC` to update the Pac-Man contribution graph on the `output` branch.