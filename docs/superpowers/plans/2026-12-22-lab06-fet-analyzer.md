# Lab 06 FET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ขยาย JFET calculator เป็น FET Bias & Q-Point Analyzer ครบ 9 คู่ device×bias (EE01–EE09) พร้อมกราฟ คำอธิบายสมการ และ validation ที่รันซ้ำได้

**Architecture:** ขยาย `Bias`/`OperatingPoint` เดิมด้วย `device`, `vg`, `vt`, `k`; รวมสูตร triode เป็น quadratic เดียวต่อ device; charts/regions/explain ตรวจ `device`; validation/fields key ด้วย `(device, mode)`; app route เดิม (`/`, `/calculate`) รับ `device` เพิ่ม

**Tech Stack:** Python 3.14 + Flask 3.1.3 + Jinja + Chart.js 4.4.4 (vendored), unittest

**Spec:** `docs/superpowers/specs/2026-12-22-lab06-fet-analyzer-design.md`

## Global Constraints

- หน่วย SI ภายใน; unit selector เท่านั้น; K รองรับ µA/V², mA/V², A/V²
- JFET fixed ใช้ `vgg` (ขนาด ≥ 0, VGS = −VGG); MOSFET fixed ใช้ `vg` (มีเครื่องหมาย)
- ห้ามมีตัวเลข/กราฟเมื่อ field error หรือ fatal; warning แสดงคู่กับตัวเลขได้
- ข้อความ UI เป็นไทย; symbol/unit เป็นละติน; เทสต์ unittest เท่านั้น
- Commit message ภาษาอังกฤษ imperative; ห้าม commit `.venv`, `.opencode/superpowers`, `_tmp`

## Review Focus

- `NaN`/`inf` ในช่องตัวเลข ต้องเป็น field error ไม่หลุดเข้า solver → เทสต์ใน Task 3
- JFET VGS > 0 ต้อง fatal `gate_forward` ทุก mode (รวม fixed ที่ vgg ติดลบ) → Task 1
- e-MOSFET `VGS = VT` พอดี ต้องเป็น cutoff ไม่ใช่ saturation → Task 1
- feedback เลือกราก physical (EE09 → 4 mA ไม่ใช่ 6.25 mA) → Task 1
- ตัวเลขกราฟต้องมี Q ตรงผลคำนวณและ bias line ตัดที่ Q (EE02, EE04, EE07, EE09) → Task 4

---

### Task 1: Solver รองรับ 3 ตระกูล + feedback

**Files:** Modify `jfet_bias/solver.py`; Test `jfet_bias/tests/test_solver.py`

**Interfaces:**
- Produces: `JFET="jfet"`, `DMOSFET="dmosfet"`, `EMOSFET="emosfet"`, `DEVICES`, `DEVICE_MODES`, `MODES=("fixed","self","divider","feedback")`, `MODE_LABELS["feedback"]`
- `Bias(mode, vdd, rd, idss=0.0, vp=0.0, rs=0.0, rg=1e6, r1=0.0, r2=0.0, vgg=0.0, vg=0.0, vt=0.0, k=0.0, device="jfet")`
- `OperatingPoint` เพิ่ม `device="jfet"`, `vt=0.0`, `k=0.0`; model ∈ `shockley|square_law|triode|cutoff`
- `gate_voltage(bias)`: divider `VDD·R2/(R1+R2)`; fixed jfet `−vgg`; fixed mosfet `vg`; self `0`
- `solve(bias)`: mode ไม่รองรับ device → `ValueError`

**Fixtures (A/V/Ω):**
- EE01 jfet fixed VDD15 RD2k VGG2 IDSS8m VP−4 → SAT ID2m VGS−2 VDS11 VDSsat2
- EE04 dmosfet fixed VDD15 RD500 VG+1 IDSS8m VP−4 → SAT ID12.5m VGS1 VDS8.75 VDSsat5
- EE05 dmosfet self VDD15 RD2k RS1k IDSS8m VP−4 → SAT ID2m VGS−2 VDS9
- EE06 dmosfet divider VDD15 RD500 RS200 R1 400k R2 100k IDSS8m VP−4 → SAT ID11.266m VGS0.7468 VDS7.1138 VDSsat4.7468
- EE07 emosfet fixed VDD15 RD2k VG4 VT2 K1m → SAT ID4m VGS4 VDS7 VDSsat2 gm4m; VG1 → CUTOFF ID0 VDS15
- EE08 emosfet divider VDD15 RD2k RS500 R1 200k R2 100k VT2 K0.5m → SAT ID2m VGS4 VDS10 VDSsat2
- EE09 emosfet feedback VDD12 RD2k VT2 K1m → SAT ID4m VGS4 VDS4 VDSsat2
- cutoff: jfet fixed VGG4 → CUTOFF; dmosfet fixed VG−5 → CUTOFF; emosfet fixed VG2 → CUTOFF
- error: jfet divider R1 10k R2 90k → `gate_forward`; jfet fixed vgg=−1 → `gate_forward`; emosfet feedback VDD2 VT2 → CUTOFF
- เดิม: J4, J5 (triode 1.6943m), triode fixtures เดิมต้องผ่าน

- [ ] เขียนเทสต์ข้างบน (FAIL ก่อน), implement `_node_voltages`, `_is_cutoff`, `_solve_saturation`, `_solve_triode`, `_operating_point`, `solve`
- [ ] รัน `.venv\Scripts\python -m unittest discover -s jfet_bias/tests -t . -v` → ผ่านทั้งหมด
- [ ] Commit `Extend solver to d-MOSFET, e-MOSFET and feedback bias`

### Task 2: Regions warnings ตาม device

**Files:** Modify `jfet_bias/regions.py`; Test `jfet_bias/tests/test_regions.py`

- cutoff JFET ยังมี "VGS(off)"; d-MOSFET มี "VP" และ "Shockley"; e-MOSFET มี "VT" และ "Cutoff"
- ohmic: Shockley "VGS − VP" / "gm = 2·k·VDS"; e-MOSFET "VGS − VT" / "gm = 2·K·VDS"
- d-MOSFET VGS > 0 (ไม่ cutoff) → info code `dmosfet_enhancement` mention "enhancement" และ "IDSS"
- vgs_zero info เฉพาะ JFET/d-MOSFET
- [ ] เทสต์ + implement + รัน + Commit `Explain cutoff and ohmic warnings per FET family`

### Task 3: Validation และ fields ต่อ (device, mode)

**Files:** Modify `jfet_bias/validation.py`, `jfet_bias/formatting.py`; Test `jfet_bias/tests/test_validation.py`

**Interfaces:**
- `defaults(device, mode)`, `parse_form(device, mode, form)`, `FIELDS[(device, mode)]`, `units_for(kind)` (เพิ่ม `kparam`)
- MESSAGES เพิ่ม `vt_positive`, `k_positive`
- field keys: vdd, vgg/vg, rd, rs, rg, r1, r2, idss, vp, vt, k; K unit codes `uAV2`/`mAV2`/`AV2`
- `parse_form`: device/mode ไม่ถูกต้อง → errors `{"device"}`/`{"mode"}`; non-finite → `number_invalid`

**Default fixtures:** jfet self/divider/fixed ค่าเดิม; emosfet fixed VG4 RD2k VT2 K1m; emosfet divider EE08; emosfet feedback EE09; dmosfet fixed VDD15 VG0 RD1.5k RG1M IDSS5m VP−2; dmosfet self/divider ค่าเดียวกับ jfet

- [ ] เทสต์: default ทุก 9 คู่ parse ได้; emosfet fixed vg=−1 ได้ VGS=−1 → cutoff ได้; VT ≤ 0 error; K ≤ 0 error; K unit mA/V² → 1e-3; NaN error; vg ติดลบ parse ได้
- [ ] implement + `format_value(kind="kparam")` + รัน + Commit `Add per-device validation fields for MOSFET parameters`

### Task 4: Charts, explain, app, templates, JS/CSS

**Files:** Modify `jfet_bias/charts.py`, `jfet_bias/app.py`, `templates/index.html`, `templates/_circuit_{fixed,self,divider}.html`, `static/app.js`, `static/style.css`; Create `jfet_bias/explain.py`, `templates/_circuit_feedback.html`, `templates/_symbol_{jfet,dmosfet,emosfet}.html`; Test `test_app.py`, `test_charts.py` (ใหม่), `test_explain.py` (ใหม่)

**Interfaces:**
- `charts.build_chart_data(op, bias)` → `{transfer:{curve,bias_line,q,x_min,x_max,y_max,curve_label,bias_label,idss}, output:{curves,load_line,vds_sat,vds_sat_y,q,y_max,cutoff,vds_sat_label}, mode, device}`
- transfer bias line: fixed `[[VGS,0],[VGS,y_max]]`; self `[[0,0],[−y_max·RS,y_max]]`; divider `[[VG,0],[VG−y_max·RS,y_max]]`; feedback `[[VDD,0],[VDD−y_max·RD,y_max]]`; y_max = 1.05·max(curve ID, IDQ)
- output family: JFET VGS = `0, VP/4, VP/2, 3VP/4`; d-MOSFET `0.75VP, 0.5VP, 0, −0.5VP`; e-MOSFET `VT + f·max(VGSQ−VT, 1.0)` f=0.25,0.5,0.75,1.0 (cutoff: ใช้ `VT + f·max(VT,1.0)`); เพิ่ม VGSQ ถ้าไม่ซ้ำ (clamp 0.005 V)
- `explain.explain(bias, op)` → list `{title, detail}` ≥ 3 ขั้น: สมการอุปกรณ์ (แทนค่า), ความสัมพันธ์ไบแอส (แทนค่า), ผล/ตรวจโซน+โหนด
- app: `/` `?device=&mode=`; POST `/calculate` อ่าน `device`; `render_page(device, mode, ...)`; template context เพิ่ม `device`, `device_label`, `device_links`, `mode_links`, `explanation`, `vds_sat_expr`, `rg_note`, `title`
- result rows: ป้าย `VDS(sat) = VGS − VP` หรือ `VDS(sat) = VGS − VT`; PD label "กำลังสูญเสียที่ FET"
- `_circuit_<mode>.html` include `_symbol_{{ device }}.html`; feedback SVG มี RG จากเดรนลงเกตและซอร์สกราวด์
- title: `FET Bias & Q-Point Analyzer`

- [ ] เขียนเทสต์ charts (EE02 transfer: bias_line ผ่าน Q, x_min=−4, x_max=0.5; EE04 x_max≥1 curve ที่ VGS=1 = 12.5 mA; EE08/EE09 Q บน load line และ output curve ผ่าน Q), explain (มี "IDSS" หรือ "K", "VT", ตัวเลข Q), app (9 คู่ POST /calculate ให้ผลตาม EE, device switching, emosfet cutoff แสดง "Cutoff", error ซ่อนตาราง/กราฟ)
- [ ] implement + รัน + Commit `Add MOSFET schematics, charts and equation walkthrough to UI`

### Task 5: Checker EE01–EE09, validation doc, README, AGENTS

**Files:** Modify `tools/check_assignment_cases.py`, `docs/validation.md`, `README.md`, `AGENTS.md`

- checker: คาดหวังคำนวณเองในไฟล์ (ไม่ import solver), ส่ง form ผ่าน Flask test client, parse HTML เดิม, ตรวจ EE01–EE09 + M1 (EE07 VG1 → cutoff), M2 (JFET divider R1 10k → fatal ไม่มีตัวเลข) ; exit 0 เมื่อผ่านครบ; `--json`
- validation.md: coverage EE01–EE09 (Expected/Observed/PASS), equation consistency 3 ตัวอย่าง (EE02/EE04/EE08 + EE09), root selection (EE03, EE08, EE09), sensitivity (RS, VG, VT), model limits (EE07 cutoff, J5 ohmic, JFET gate_forward), reproduce commands, limitations
- README: อัปเดตชื่อ/ฟีเจอร์ 9 เคส, วิธีรัน, checker ใหม่
- AGENTS: อัปเดต stack/ขอบเขต
- [ ] รัน `.venv\Scripts\python tools\check_assignment_cases.py` → 9/9 + model limits PASS; รัน unittest ทั้งหมด → OK; Commit `Validate EE01-EE09 and document the three-family analyzer`

### Task 6: ตรวจ UI จริงในเบราว์เซอร์ + fresh clone check

- [ ] เปิด Flask, เช็กหน้า JFET self, d-MOSFET fixed EE04, e-MOSFET fixed EE07, EE08 divider, EE09 feedback, EE07 cutoff → ค่าตรง, กราฟ/Q ตรง, ไม่มี console error (ใช้ browser tool ถ้าจำเป็น)
- [ ] git status clean; รัน test + checker อีกรอบ; push branch `lab06-fet-analyzer`
