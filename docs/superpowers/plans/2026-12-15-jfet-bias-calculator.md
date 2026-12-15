# JFET Bias Calculator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a local Flask web app that solves three n-channel JFET DC bias topologies, draws the circuit and the two characteristic graphs, and reports theory-based errors instead of invalid numbers.

**Architecture:** `jfet_bias/solver.py` is a pure solver (SI units, no Flask) that returns a region-tagged operating point; `validation.py` owns input parsing/unit normalisation and tier-1/1b errors; `regions.py` owns tier-2 warnings; `app.py` is a thin Flask layer that renders one page (form + banner + table + two Chart.js canvases + one SVG schematic per mode).

**Tech Stack:** Python 3.14, Flask, Jinja2, unittest, Chart.js 4.4.4 (vendored), inline SVG.

**Spec:** `docs/superpowers/specs/2026-12-15-jfet-bias-calculator-design.md`

## Global Constraints

- SI inside the app: volts, amps, ohms. Unit selectors convert at the form edge only.
- `VGS ≤ 0` always; `VP < 0`; `VDD > 0`; every resistance `> 0`; `IDSS > 0`.
- Saturation: `VDS ≥ VGS − VP`. Ohmic: `0 ≤ VDS ≤ VGS − VP`. Cutoff: `VGS ≤ VP` (fixed bias only).
- Invalid input ⇒ no numbers, no graphs. Fatal result ⇒ same.
- No JS test runner and no Node: all automated tests are Python `unittest`.
- Display rounding: 3 significant figures; tests compare to 1e-3 relative.
- Thai UI text, Latin symbols/units.

## Review Focus

- A number typed with a suffix (`2.2k`) must be rejected with the unit hint, never parsed loosely.
- A previously successful result must not survive an invalid submit (no stale table/chart).
- Ohmic Q points must be solved with the triode model, not Shockley with a warning.
- An empty or non-numeric field must not raise a traceback (500) on either GET or POST.
- Switching mode must never carry the other mode's inputs into the form.

---

### Task 1: Package skeleton, venv, Flask smoke page

**Files:**
- Create: `requirements.txt`, `jfet_bias/__init__.py`, `jfet_bias/app.py`, `jfet_bias/templates/index.html`, `jfet_bias/static/style.css`, `jfet_bias/tests/__init__.py`, `jfet_bias/tests/test_app.py`
- Test: `jfet_bias/tests/test_app.py`

**Interfaces:**
- Produces: `jfet_bias.app.create_app() -> Flask`; route `GET /` returns 200 with `<title>JFET Bias Calculator</title>`.

- [ ] **Step 1:** `python -m venv .venv` then `.venv\Scripts\python -m pip install flask` and pin `requirements.txt` to `flask>=3.1`.
- [ ] **Step 2:** Write `test_app.py::test_index_renders` asserting `client.get("/").status_code == 200` and the title text.
- [ ] **Step 3:** Run it; expect `ModuleNotFoundError`.
- [ ] **Step 4:** Implement `create_app()` + minimal template; run again; expect PASS.
- [ ] **Step 5:** Commit (only when the student asks for a commit).

### Task 2: Saturation solver for three modes

**Files:** `jfet_bias/solver.py`, `jfet_bias/tests/test_solver.py`

**Interfaces:**
- Produces: `Bias(mode, vdd, rd, rs, rg, r1, r2, vgg, idss, vp)`; `solve(bias) -> OperatingPoint`; `OperatingPoint.region ∈ {"saturation","ohmic","cutoff"}`, fields `id, vgs, vds, vg, vd, vs, gm, gds, pd, vds_sat, model`.

- [ ] **Step 1:** Write fixtures from spec §9.1: self `ID 1.0734 mA, VGS −1.0734, VDS 12.3166`; divider `ID 1.9800, VGS −0.7414, VDS 10.0501`; fixed `ID 1.2500, VGS −1.0, VDS 13.125`.
- [ ] **Step 2:** Run; expect `ImportError`.
- [ ] **Step 3:** Implement quadratic build + root filter (`0 ≤ ID ≤ IDSS`, `VP ≤ VGS ≤ 0`, `VDS ≥ VDS(sat)`).
- [ ] **Step 4:** Run; expect PASS; add `test_gm_saturation` (`gm = 2√(IDSS·ID)/|VP|`).
- [ ] **Step 5:** Commit on request.

### Task 3: Triode branch and no-solution handling

**Files:** `jfet_bias/solver.py`, `jfet_bias/tests/test_solver.py`

**Interfaces:**
- Produces: `SolverError(code, text)` raised for `fatal` outcomes; triode results carry `model="triode"`, `region="ohmic"`.

- [ ] **Step 1:** Tests: self `RD 20 kΩ` ⇒ `ID 0.702917 mA, VDS 0.238740, region ohmic`; fixed `RD 20 kΩ, VGG 1 V` ⇒ `ID 0.732181, VDS 0.356374`; divider `VDD 5.7, R1 187.4 k, R2 125 k, RD 4.69 k, RS 4.57 k` ⇒ `ID 0.597939, VGS −0.451853, VDS 0.163081`; fixed cutoff `VGG 2 V ⇒ ID 0, region cutoff`.
- [ ] **Step 2:** Run; expect failures.
- [ ] **Step 3:** Implement triode coefficients (§6.3b) and root filter `0 ≤ VDS ≤ VGS − VP`.
- [ ] **Step 4:** Run; expect PASS.
- [ ] **Step 5:** Test `VGS > 0` and no-valid-root ⇒ `SolverError`; implement; PASS.

### Task 4: Input validation and unit handling

**Files:** `jfet_bias/validation.py`, `jfet_bias/formatting.py`, `jfet_bias/tests/test_validation.py`

**Interfaces:**
- Produces: `FIELDS: dict[mode, list[Field]]`; `parse_form(mode, form) -> tuple[Bias | None, dict[str, str]]`; `format_value(value, unit) -> str`.

- [ ] **Step 1:** Tests: `2.2k` ⇒ error on that field; `VDD=0`, `RD=-1`, `IDSS=0`, `VP=2`, `VGG=-1`, empty field ⇒ the spec's message keys; `2.2` + `kΩ` ⇒ 2200.0.
- [ ] **Step 2:** Run; expect failures.
- [ ] **Step 3:** Implement parse + rules (spec §6.4 tier 1).
- [ ] **Step 4:** Run; expect PASS.

### Task 5: Region warnings

**Files:** `jfet_bias/regions.py`, `jfet_bias/tests/test_regions.py`

**Interfaces:**
- Produces: `warnings_for(op: OperatingPoint) -> list[dict]` with `{"code","level","text"}`.

- [ ] **Step 1:** Tests: ohmic ⇒ warning containing both `VDS` and `VDS(sat)` numbers; cutoff ⇒ warning naming `VGS(off)`; saturation ⇒ `[]`; `VDS ≤ 0` ⇒ warning; `VGS == 0` ⇒ boundary note.
- [ ] **Step 2:** Run; expect failure.
- [ ] **Step 3:** Implement with `format_value`.
- [ ] **Step 4:** Run; expect PASS.

### Task 6: Page — form, circuit SVGs, results, charts

**Files:** `jfet_bias/app.py`, `jfet_bias/templates/index.html`, `jfet_bias/templates/_circuit_*.html`, `jfet_bias/static/app.js`, `jfet_bias/static/style.css`, `jfet_bias/static/chart.umd.min.js`, `jfet_bias/tests/test_app.py`

**Interfaces:**
- Consumes: `parse_form`, `solve`, `warnings_for`, `format_value`.
- Produces: `GET /?mode=...`, `POST /calculate`, both rendering `index.html` with `fields, values, errors, op, warnings, fatal, chart_data, mode`.

- [ ] **Step 1:** Route tests: valid POST renders `1.073` and a canvas; invalid POST renders the message and **no** `<table class="results">`; `GET /?mode=fixed` shows `VGG` field only; `POST` with `mode=fixed` keeps fixed fields.
- [ ] **Step 2:** Run; expect failures.
- [ ] **Step 3:** Implement routes + templates + `app.js` charts (transfer with bias line, output with 4 curves + load line + VDS(sat) boundary + Q marker) and the three schematics.
- [ ] **Step 4:** Run tests; expect PASS.
- [ ] **Step 5:** Vendor `chart.umd.min.js` locally (curl) and re-run without network assumptions.

### Task 7: Validation doc and local demo

**Files:** `docs/validation.md`, `README.md`

- [ ] **Step 1:** Write `docs/validation.md` with hand calculation, app output, PASS for the three defaults + one triode case + one error case.
- [ ] **Step 2:** Run the full suite: `.venv\Scripts\python -m unittest discover -s jfet_bias/tests -t . -v`; expect all PASS.
- [ ] **Step 3:** Start `.venv\Scripts\python -m jfet_bias.app`, open `http://127.0.0.1:5000`, walk the three modes and one error case.
- [ ] **Step 4:** Commit on request, then push only on explicit instruction.
