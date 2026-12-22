# AGENTS.md

## Project

**JFET-PROJECT** — FET Bias & Q-Point Analyzer for the comproEE class (Lab 06).

- Remote: `https://github.com/Tarkab67/JFET-PROJECT.git` (branch `main`; feature work on `lab06-fet-analyzer`)
- Scope: n-channel JFET, d-MOSFET and e-MOSFET across 4 DC bias circuits — 9 device×mode pairs
  (EE01–EE09): JFET (fixed, self, divider), d-MOSFET (fixed, self, divider),
  e-MOSFET (fixed, divider, feedback). Out of scope: P-channel, AC, temperature.
- Stack (chosen 2026-12-15): Python 3.14 + Flask + Jinja + Chart.js (vendored), tests in
  `unittest`. App package is `jfet_bias/`; run `.venv\Scripts\python -m jfet_bias.app`.
- Key modules: `solver.py` (Shockley / square-law / triode, physical-root filter),
  `validation.py` (`FIELDS[(device, mode)]`, units incl. K in µA/V²·mA/V²·A/V²),
  `regions.py`, `explain.py`, `charts.py`, `app.py`.
- Checks:
  - `.venv\Scripts\python -m unittest discover -s jfet_bias/tests -t . -v` (105 tests)
  - `.venv\Scripts\python tools\check_assignment_cases.py` (EE01–EE09 + M1–M3, 12/12 PASS;
    expected values computed independently of the solver)
- Docs: `docs/validation.md` (rubric evidence), design/plan under `docs/superpowers/`.

## Working agreement

- Never commit directly to `main`; use a feature branch (`lab06-fet-analyzer`).
- Ask before picking a stack, folder layout, or dependencies.
- Never commit secrets (`.env`, API keys). `.gitignore` already covers the
  common cases.
- Commit messages in English, imperative mood; keep commits focused.
- Use the superpowers workflow skills (`brainstorming` before building
  anything non-trivial, `writing-plans` for multi-step work,
  `test-driven-development`, `systematic-debugging`,
  `verification-before-completing`).
- UI text is Thai; symbols/units are Latin; numbers only in inputs with unit selectors.

## OpenCode setup in this repo

- `opencode.json` loads the vendored superpowers plugin from
  `./.opencode/superpowers`.
- That folder is git-ignored (see `.opencode/README.md` to restore or update it).
