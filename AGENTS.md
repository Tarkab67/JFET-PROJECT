# AGENTS.md

## Project

**JFET-PROJECT** — JFET project for the comproEE class.

- Remote: `https://github.com/Tarkab67/JFET-PROJECT.git` (branch `main`)
- Stack (chosen 2026-12-15): Python 3.14 + Flask + Jinja + Chart.js (vendored), tests in
  `unittest`. App package is `jfet_bias/`; run `.venv\Scripts\python -m jfet_bias.app`.

## Working agreement

- Ask before picking a stack, folder layout, or dependencies; nothing is
  scaffolded yet on purpose.
- Never commit secrets (`.env`, API keys). `.gitignore` already covers the
  common cases.
- Commit messages in English, imperative mood; keep commits focused.
- Use the superpowers workflow skills (`brainstorming` before building
  anything non-trivial, `writing-plans` for multi-step work,
  `test-driven-development`, `systematic-debugging`,
  `verification-before-completing`).

## OpenCode setup in this repo

- `opencode.json` loads the vendored superpowers plugin from
  `./.opencode/superpowers`.
- That folder is git-ignored (see `.opencode/README.md` to restore or update it).
