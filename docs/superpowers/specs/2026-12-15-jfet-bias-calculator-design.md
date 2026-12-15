# JFET Multi-Mode Bias Calculator & Simulator — Design

- Date: 2026-12-15
- Status: approved (student, 2026-12-15) — triode branch included, fixtures self-derived
- Repo: `JFET-PROJECT` (new app, independent of `Gitlab-for-class`)
- Scope size: project (full design)

## 1. Intent and why

The student needs one web tool for the comproEE class that behaves like a real
JFET bias calculator instead of a formula sheet:

- the user sets every circuit input themselves (supplies, resistors, device
  parameters),
- the app returns numbers, a circuit drawing that matches those inputs, and the
  JFET characteristic graphs,
- and when the entered values cannot produce a theoretically valid operating
  point, the app says **error** and states **which theory rule broke and why**,
  instead of quietly printing a number.

The value is in the last part. A calculator that prints `ID = 7.3 mA` for a
circuit that is actually in cutoff teaches the wrong thing; the error text is
what makes the app usable for study and defensible in a lab report.

## 2. Goals

1. Three n-channel JFET DC bias topologies, switchable on one page:
   **self-bias**, **voltage-divider bias**, **fixed bias**.
2. Fully user-supplied inputs, with sane defaults so the page works on load.
3. Numeric outputs for every node/quantity a lab report needs.
4. An SVG circuit drawing per mode, labelled with the values the user entered.
5. Two interactive graphs: transfer characteristic (ID–VGS) and output
   characteristic (ID–VDS) with DC load line and the Q point.
6. Two-tier error handling (see §6): invalid inputs block the calculation;
   operating-region problems still show numbers but carry a theory-based
   warning.
7. Automated tests for the solver, the error taxonomy, and the routes.

## 3. Non-goals

- No AC / small-signal analysis (gm is reported, but no gain, no Bode plot).
- No SPICE / ngspice integration (that stays in the Lab 04 work).
- No database, accounts, saved history, or PDF/CSV export.
- No Thai/English language switch (UI is Thai; symbols and units stay Latin).
- No mobile app, no offline/PWA packaging.

## 4. Anti-goals

- Printing a number for an input set that has no valid operating point.
- A warning that says "invalid" without naming the violated condition or the
  formula behind it.
- Hard-coded lab values presented as computed results.
- Reusing the old BJT app's code by copy-paste without re-deriving the JFET
  equations (the Shockley model is a different device model).

## 5. Constraints

- Python 3.14 / 3.15 are installed; **Node/npm are not** (verified 2026-12-15),
  so all automated testing is Python `unittest` — no JS test runner.
- Flask + Jinja is available as the only server framework considered; Chart.js
  must be vendored as a local static file (no CDN dependency at demo time).
- Runs locally on `127.0.0.1:5000`; must also be usable on a projector at
  ~1280×720 and on a phone-width screen (responsive CSS, no horizontal scroll).
- Verified 2026-12-15: `python` = 3.14 (32-bit, `C:\Program Files (x86)\Python314-32`),
  pip 25.2 works, **Flask is not installed globally** (so a project venv is
  required), PyPI is reachable, and Chart.js 4.4.4 downloads locally
  (`chart.umd.min.js`, 205,749 bytes). Target interpreter: **Python 3.14**.
- Repo has no commits yet beyond its initial README; the app is new work in
  `JFET-PROJECT`.

## 6. Behaviour specification

### 6.1 Sign conventions (fixed for the whole app)

- `VDD > 0` single positive supply; `VGG` for fixed bias is entered as a
  **magnitude** (V), the app applies `VGS = −VGG`.
- `VP = VGS(off) < 0` for an n-channel JFET (e.g. −2.0 V).
  `IDSS > 0` (mA). The user may enter VP as a negative number only; a positive
  VP is an input error, not a silently flipped sign.
- Shockley model, valid for `VP ≤ VGS ≤ 0`:
  `ID = IDSS·(1 − VGS/VP)²`
- Saturation (active) region condition: `VDS ≥ VGS − VP`.
- Ohmic (triode) region: `0 < VDS < VGS − VP`.
- Cutoff: `VGS ≤ VP` ⇒ `ID = 0`.

### 6.2 Modes and inputs

| Mode | Inputs | Default |
|------|--------|---------|
| Self-bias | VDD, RD, RS, RG, IDSS, VP | 15 V, 1.5 kΩ, 1 kΩ, 1 MΩ, 5 mA, −2 V |
| Voltage divider | VDD, R1, R2, RD, RS, IDSS, VP | 15 V, 200 kΩ, 18 kΩ, 1.5 kΩ, 1 kΩ, 5 mA, −2 V |
| Fixed bias | VDD, VGG, RD, RG, IDSS, VP | 15 V, 1 V, 1.5 kΩ, 1 MΩ, 5 mA, −2 V |

RG is an input for completeness (it sets input impedance, not the DC point) and
is reported, never used to solve the bias point.

Units: the number and its unit are **separate controls** — a numeric box plus a
unit selector (Ω / kΩ / MΩ for resistors, default kΩ; µA / mA / A for IDSS,
default mA; V for every voltage). No free-text suffixes: `2.2k` is a rejected
input with the message "ใส่ตัวเลขในช่อง แล้วเลือกหน่วยจากเมนู". One way to
enter a value means one way to make a 1000× mistake, and `validation.py` has a
single normalisation path (multiply by the selected unit) that the tests can
enumerate exhaustively.

### 6.3 Solver equations

Derivation used for every mode comes from the same two equations
(`VGS` from the bias network, Shockley), solved as a quadratic in `ID`.

**Self-bias** — gate at 0 V through RG:
- `VGS = −ID·RS`
- `IDSS·(RS/VP)²·ID² + (2·IDSS·RS/VP − 1)·ID + IDSS = 0`
- Valid root: `0 ≤ ID ≤ IDSS` and `VP ≤ VGS ≤ 0`; if both roots pass, take the
  smaller (the textbook self-bias solution).
- `VD = VDD − ID·RD`, `VS = ID·RS`, `VG = 0`, `VDS = VD − VS = VDD − ID·(RD+RS)`

**Voltage divider**:
- `VG = VDD·R2/(R1+R2)`, `VGS = VG − ID·RS`
- With `u = 1 − VG/VP`, `m = RS/VP`:
  `IDSS·m²·ID² + (2·IDSS·u·m − 1)·ID + IDSS·u² = 0`
- `VD = VDD − ID·RD`, `VS = ID·RS`, `VDS = VDD − ID·(RD+RS)`

**Fixed bias**:
- `VGS = −VGG`; if `VGG ≥ |VP|` ⇒ cutoff (`ID = 0`), otherwise
  `ID = IDSS·(1 + VGG/VP)²`
- `VD = VDD − ID·RD`, `VS = 0`, `VG = VGS` (gate at −VGG), `VDS = VDD − ID·RD`

**Reported for every mode**: `ID`, `VGS`, `VDS`, `VG`, `VD`, `VS`, `gm`,
`P_D = ID·VDS`, plus `VD_sat = VGS − VP` as the saturation boundary.

### 6.3b Ohmic (triode) branch

The Shockley equation only holds for `VDS ≥ VGS − VP`. When the saturation
solution lands below that boundary, the operating point is solved again with
the triode model, so the numbers on screen are the real operating point:

- `k = IDSS / VP²` (A/V²)
- `ID = k·[2·(VGS − VP)·VDS − VDS²]`, valid for `0 ≤ VDS ≤ VGS − VP`, `VGS ≤ 0`
- Substituting the same bias-network relations turns this into a quadratic in
  `ID` in every mode:
  - self-bias: `VGS = −ID·RS`, `VDS = VDD − ID·RT`
  - voltage divider: `VGS = VG − ID·RS`, `VDS = VDD − ID·RT`
  - fixed bias: `VGS = −VGG`, `VDS = VDD − ID·RD`
  (`RT = RD + RS`; closed-form coefficients in `solver.py`, no iteration)
- Root selection: `0 ≤ ID ≤ VDD/RT`, `0 ≤ VDS ≤ VGS − VP`, `VGS ≤ 0`. If no
  root qualifies, the route reports a tier-1b fatal result.
- `gm = 2·k·VDS` in this region (not the saturation form);
  `gds = 2·k·(VGS − VP − VDS)`.
- The banner states that the numbers come from the triode model, with the
  computed `VDS` and the violated `VDS ≥ VGS − VP` condition.


### 6.4 Error handling — two tiers

**Tier 1 — input errors (red field message, no result at all).**
The page keeps the typed value, marks the field, prints the theory reason, and
shows no result table, no graphs, no Q point. The previous result must not
linger.

| Condition | Message (theory) |
|-----------|------------------|
| `VDD ≤ 0` | แหล่งจ่าย VDD ต้องมากกว่า 0 V |
| any R ≤ 0 | ตัวต้านทานต้องมากกว่า 0 Ω (R = 0 ไม่ใช่วงจร bias) |
| `IDSS ≤ 0` | IDSS คือกระแสอิ่มตัวที่ VGS = 0 ต้องมากกว่า 0 |
| `VP ≥ 0` | VP = VGS(off) ของ n-channel JFET ต้องติดลบ (เช่น −2 V) |
| `VGG < 0` (fixed bias) | VGG กรอกเป็นขนาดของแหล่งจ่ายลบ ต้อง ≥ 0 |
| non-numeric / empty required field / suffix typed into a number box | กรุณากรอกตัวเลขในช่อง แล้วเลือกหน่วยจากเมนู |

**Tier 1b — fatal result (discovered after solving, no numbers shown).**
One rule cannot be checked from the inputs alone: a solution can satisfy the
quadratic and still be physically impossible. The route must therefore also
suppress the result table and graphs when the classifier returns `fatal`, and
show the banner at form level (there is no single field to paint red).

| Condition | Message (theory) |
|-----------|------------------|
| `VGS > 0` (any mode, after root selection) | เกต-แชนเนลเป็นไดโอด: VGS = … > 0 ทำให้รอยต่อเกตนํา โมเดล Shockley ใช้ได้เฉพาะ VGS ≤ 0 |
| quadratic มีรากจริงแต่ไม่มีรากใดอยู่ในช่วง `0 ≤ ID ≤ IDSS` และ `VP ≤ VGS ≤ 0` | วงจรไม่มีจุดสมดุลในโซนอิ่มตัวตามโมเดล Shockley (ตรวจ RS/R1/R2) |

**Tier 2 — operating-region warnings (numbers shown + amber/red banner).**
The result table and graphs stay visible because the operating point is real;
the banner names the violated condition.

| Condition | Banner (theory) |
|-----------|-----------------|
| `VGS ≤ VP` | จุด Q อยู่โซน cutoff: VGS = … ≤ VGS(off) = … ⇒ ID = 0 ตาม Shockley |
| `0 < VDS < VGS − VP` | VDS = … < VDS(sat) = VGS − VP = … ⇒ จุด Q อยู่โซน ohmic (ไม่ใช่อิ่มตัว) — ตัวเลขในตารางคำนวณด้วยโมเดลโซน ohmic §6.3b ไม่ใช่ Shockley, gm ใช้ `2·k·VDS` |
| `VDS ≤ 0` | VDS ≤ 0 เป็นไปไม่ได้กับแหล่งจ่ายบวก: RD+RS ใหญ่เกินหรือ VDD ต่ำเกิน |
| `VGS = 0` พอดี | ขอบบนของโมเดล: VGS = 0 ⇒ ID = IDSS (กระแสสูงสุด) — ไม่ใช่ error แต่ควรรู้ตัว |

Boundary values (`VDS = VGS − VP`) are reported as **saturation boundary**,
not as an error: note the exact equality in the banner text.

### 6.5 Screen layout (single page)

```
┌───────────────────────────────────────────────────────────────┐
│ JFET Bias Calculator   [Self-bias][Voltage divider][Fixed]    │
├───────────────┬───────────────────────────────────────────────┤
│ INPUTS        │  [ error / warning banner ]                    │
│ VDD  [ 15 ] V │  ┌──────────────┐  ┌───────────────────────┐  │
│ RD   [1.5]kΩ  │  │ circuit SVG  │  │ results table         │  │
│ RS   [  1]kΩ  │  │ (mode shape) │  │ ID 1.07 mA            │  │
│ RG   [  1]MΩ  │  └──────────────┘  │ VGS −1.07 V …         │  │
│ IDSS [  5]mA  │  ┌──────────────┐  ┌───────────────────────┐  │
│ VP   [ −2] V  │  │ ID–VGS graph │  │ ID–VDS + load line    │  │
│ [ Calculate ] │  └──────────────┘  └───────────────────────┘  │
└───────────────┴───────────────────────────────────────────────┘
```

Graphs: Chart.js line charts with the Q point marked; the output chart draws 4
`VGS` curves (VGS = 0, VP/4, VP/2, 3VP/4) plus the DC load line
(`ID = (VDD − VDS)/(RD+RS)`) and the `VDS(sat) = VGS − VP` boundary.

Circuit: one hand-drawn SVG per mode, values injected as text labels; the Q
point is not drawn on the schematic (only on graphs) to keep the drawing legible.

### 6.6 Mode switching

Mode switching is a **server-side GET** `/?mode=self|divider|fixed`: the
defaults for each mode live once, in Python, and the route renders the form for
that mode with `GET`-safe values. A change of the mode selector submits the GET
form, so switching works without JavaScript and the three default sets cannot
drift apart in a second implementation. The GET never calculates — the user
presses **คำนวณ** (POST `/calculate`). A POST carries the mode in a hidden
field, re-renders that mode on error, and always replaces the previous result
with either the new result or the error banner (never leaves a stale table).

## 7. Approaches considered

| | A. Static single-page (HTML+JS+Chart.js) | B. Flask + Python solver (**chosen**) | C. Flask + matplotlib PNG |
|---|---|---|---|
| Install to run | none (double-click) | Python + venv | Python + venv + matplotlib |
| Automated tests | none without Node (absent) | `unittest` on the real equations | `unittest` on equations |
| Evidence for the report | manual only | test names + expected values per rule | manual + image diffs |
| Interactive graphs | yes | yes | no (static PNG) |
| Shareable link later | GitHub Pages | needs a host | needs a host |

A wins on portability, C wins on dependency count, **B wins on the thing this
project is actually about**: the theory-error rules are only credible if they
are code with tests. Python is already installed and the course context is
Python/Flask, so B also matches what the class expects to read.

**Decision:** the student chose **B (Flask + Python solver + vendored Chart.js)**
on 2026-12-15, and chose to build a new app in `JFET-PROJECT` rather than extend
`Gitlab-for-class`.

## 8. Architecture

```
JFET-PROJECT/
  jfet_bias/
    __init__.py
    solver.py          # pure functions: solve_self_bias / solve_divider / solve_fixed_bias
    validation.py      # input parsing, unit normalisation, tier-1 errors, tier-1b fatal results
    regions.py         # tier-2 operating-region classification + message keys
    formatting.py      # number/unit rendering (V, mV, mA, kΩ)
    app.py             # Flask app factory + routes (/, /calculate), __main__ entry
    templates/
      index.html       # form + banner + results + graphs mount
      _circuit_self.html
      _circuit_divider.html
      _circuit_fixed.html
    static/
      style.css
      app.js           # reads result JSON from the page, draws the 2 charts
      chart.umd.min.js # vendored Chart.js
    tests/
      test_solver.py
      test_validation.py
      test_regions.py
      test_app.py
  docs/
    superpowers/specs/2026-12-15-jfet-bias-calculator-design.md
    validation.md      # hand calculations vs app output, per mode
  requirements.txt     # flask
  README.md            # run + test commands, screenshot, theory table
```

`solver.py` has **no Flask import** and returns plain dicts, so tests exercise
the physics without a request context. Routes only parse → validate → solve →
classify → render.

## 9. Testing strategy

### 9.1 Golden fixtures (hand-computed, 2026-12-15)

Default inputs per mode, computed by hand from §6.3 and re-derived with a
throwaway Python check. These are the values `test_solver.py` must reproduce and
`docs/validation.md` must show line by line.

| Mode | ID | VGS | VDS | VDS(sat) | gm |
|------|----|-----|-----|----------|-----|
| Self-bias (15 V, 1.5 kΩ, 1 kΩ, 5 mA, −2 V) | 1.0734 mA | −1.0734 V | 12.3166 V | 0.9266 V | 2.3166 mA/V |
| Voltage divider (15 V, 200 kΩ, 18 kΩ, 1.5 kΩ, 1 kΩ, 5 mA, −2 V) | 1.9800 mA | −0.7414 V | 10.0501 V | 1.2586 V | 3.1464 mA/V |
| Fixed bias (15 V, VGG 1 V, 1.5 kΩ, 5 mA, −2 V) | 1.2500 mA | −1.0000 V | 13.1250 V | 1.0000 V | 2.5000 mA/V |

`VG` for the divider case is 1.2385 V. Every default lands in saturation, so a
fresh page always demonstrates a valid Q point.

Triode (ohmic) fixtures, same device (IDSS 5 mA, VP −2 V, k = 1.25 mA/V²):

| Mode | Inputs | ID | VGS | VDS | gm |
|------|--------|----|-----|-----|-----|
| Self-bias | VDD 15 V, RD 20 kΩ, RS 1 kΩ | 0.702917 mA | −0.702917 V | 0.238740 V | 0.5969 mA/V |
| Fixed bias | VDD 15 V, VGG 1 V, RD 20 kΩ | 0.732181 mA | −1.000000 V | 0.356374 V | 0.8909 mA/V |
| Voltage divider | VDD 5.7 V, R1 187.4 kΩ, R2 125 kΩ, RD 4.69 kΩ, RS 4.57 kΩ | 0.597939 mA | −0.451853 V | 0.163081 V | 0.4077 mA/V |

`gm` in these rows is the triode value `2·k·VDS`.

- `test_solver.py`: one hand-computed fixture per mode (values in the doc's
  validation table), plus boundary cases (`VGS = 0`, `VGS = VP`, `VD_sat`
  equality, `VDS ≤ 0`, quadratic with no real root).
- `test_validation.py`: every tier-1 rule, including that a rejected form never
  produces a result payload.
- `test_regions.py`: cutoff vs ohmic vs saturation classification, and that
  region text contains the numeric condition (not just the word "error").
- `test_app.py`: Flask test client — GET `/` renders defaults, POST valid input
  renders numbers, POST invalid input renders the field error and no result,
  mode switch preserves the mode.
- Tolerance: `ID`, `VDS`, `VGS` compared with `assertAlmostEqual` to 1e-6
  relative; displayed values rounded to 3 significant figures.

## 10. Verification / validation deliverable

`docs/validation.md` holds, per mode: inputs, hand calculation, app output,
PASS/FAIL, and a screenshot reference. The student re-runs the full test command
and repeats the browser checks before submission, and the README states which
parts were AI-assisted.

## 11. Calls left to the builder

- Exact rounding rules per column and table styling.
- Chart axis ranges and tick density (must keep the Q point visible when it is
  near an edge).
- Accessibility details (labels, focus order, colour contrast).
- Whether the banner is amber for warnings and red for errors (styling only).

## 12. Leads / open items for the plan

1. Scaffold `jfet_bias/` + venv + `requirements.txt`, confirm Flask runs on
   Python 3.14/3.15.
2. Implement `validation.py` → `solver.py` → `regions.py` test-first.
3. Build the page shell, then the three SVG schematics, then the charts.
4. Write `docs/validation.md` with the hand calculations, then browser-check.
5. Commit and (on the student's instruction) push to
   `https://github.com/Tarkab67/JFET-PROJECT`.
