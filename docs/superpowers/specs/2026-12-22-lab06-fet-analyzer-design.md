# Lab 06 — FET Bias & Q-Point Analyzer (3 families, 9 cases) — Design

## 1. Intent and why

ต่อยอด JFET Bias Calculator (Lab 5) ให้เป็น FET Bias & Q-Point Analyzer ตามใบงาน Lab 06
ผู้ใช้เลือกชนิด FET (JFET / d-MOSFET / e-MOSFET) และวงจรไบแอสที่รองรับ รวม 9 กรณี EE01–EE09
กรอกพารามิเตอร์จริง เห็นวงจร ผล Q-point พร้อมโหนด VG/VD/VS สถานะโซน กราฟ Transfer×Bias และ
Drain Load Line และคำอธิบายสมการที่มา เพื่อใช้อธิบายผลทางวิศวกรรมอิเล็กทรอนิกส์ได้

## 2. Goals

- รองรับ 9 คู่ device×bias: JFET (fixed, self, divider), d-MOSFET (fixed, self, divider),
  e-MOSFET (fixed, divider, feedback) ตาม EE01–EE09
- สมการ: Shockley `ID = IDSS(1 − VGS/VP)²` (JFET/d-MOSFET, saturation + triode),
  `ID = K(VGS − VT)²` (e-MOSFET, saturation + triode), feedback `VGS = VD = VDD − ID·RD`
- ????????????????: ?????????????????????, ?????? cutoff, ????? ohmic, ?????? VGS > 0 ??? JFET
- UI ไทย: เลือก device/mode ผ่านลิงก์, ฟอร์มเปลี่ยนตามคู่ที่เลือก, schematic แยกสัญลักษณ์
  JFET/d-MOSFET/e-MOSFET, การ์ดผลลัพธ์ + การ์ด "สมการและเหตุผล", กราฟ 2 ใบ
- Validation ใหม่ EE01–EE09 + checker ที่คำนวณคาดหวังเองจากสมการ (ไม่เรียก solver)

## 3. Non-goals

- P-channel, AC/small-signal analysis, temperature effects, ตัวต้านทานจริงคลาดเคลื่อน
- แก้ solver ให้รองรับ device×bias นอกเหนือ 9 คู่ (เช่น e-MOSFET self-bias)
- เปลี่ยน stack (ยัง Flask + Jinja + Chart.js vendored, Python ล้วน, unittest)

## 4. Anti-goals

- ห้ามใช้ Shockley กับ e-MOSFET หรือปล่อยให้ VGS > 0 ของ JFET ผ่านเป็นคำตอบ
- ห้ามแสดงตัวเลขเมื่ออินพุตผิดหรือแบบจำลองไม่ครอบคลุมโดยไม่มีคำอธิบาย
- ห้ามแสดงกราฟที่ไม่ตรงกับผลคำนวณ (ทุกกราฟมาจาก `solve()` ชุดเดียวกัน)

## 5. Constraints

- หน่วย SI ภายใน; ฟอร์มมี unit selector เท่านั้น (ไม่พิมพ์ suffix); K ในหน่วย mA/V² ได้
- 2 ชั้น error: (1) field error ต่อช่อง / fatal banner เมื่อ solver ปฏิเสธ —
  ไม่มีตัวเลข/กราฟ; (2) warning banner เมื่อมีคำตอบแต่ต้องเตือน
- `Bias` เดิมยังใช้กับ JFET ได้ (device default `jfet`), field `vgg` ของ JFET คงความหมายขนาดแหล่งลบ
- เพิ่ม `vg` (มีเครื่องหมาย) สำหรับ MOSFET fixed, `vt`, `k`
- ค่า default ของ JFET เดิมคงเดิม

## 6. Behaviour

### 6.1 Device × Mode

| device | modes | gate/DC relation |
|---|---|---|
| jfet | fixed, self, divider | fixed VGS=−VGG; self VGS=−ID·RS; divider VGS=VG−ID·RS |
| dmosfet | fixed, self, divider | fixed VGS=VG (มีเครื่องหมาย); อื่นเหมือน JFET; VGS>0 ได้ |
| emosfet | fixed, divider, feedback | fixed VGS=VG; divider VGS=VG−ID·RS; feedback VGS=VD=VDD−ID·RD (RS=0) |

Cutoff: JFET/d-MOSFET เมื่อ VGS ≤ VP; e-MOSFET เมื่อ VGS ≤ VT; feedback เมื่อ VDD ≤ VT.
JFET VGS > 0 → `SolverError("gate_forward")` (เกตเป็นรอยต่อ pn).
d-MOSFET VGS > 0 → ใช้ได้, ID > IDSS ได้, แสดง info banner.

### 6.2 Solver

- `_node_voltages(bias, id)` คืน vg, vs, vgs, vd, vds, vds_sat
  (feedback: vg = vd = VDD − ID·RD; vds_sat = VGS − VT สำหรับ e-MOSFET, VGS − VP อื่น)
- Saturation: fixed แทนตรง; self/divider/feedback แก้ quadratic ตาม derivation ใน plan
  แล้วกรองราก: ID ≥ 0, VGS > threshold, JFET VGS ≤ 0, VDS ≥ VDS(sat), VDS ≥ 0
- Triode: quadratic ทั่วไป `ID = kt[2(VGS−Vth)VDS − VDS²]`
  (kt = IDSS/VP² หรือ K; feedback ใช้ VG0=VDD, s=t=RD) กรอง 0 ≤ VDS ≤ VDS(sat), VGS > threshold
- ไม่มีราก → `no_operating_point` (ข้อความไทยแยก device); JFET forward → `gate_forward`
- `OperatingPoint` เพิ่ม `device`, `vt`, `k`; model: shockley / square_law / triode / cutoff
- gm/gds: saturation Shockley `2√(IDSS·ID)/|VP|`; square-law `2√(K·ID)`; triode `2kt·VDS`,
  `gds = 2kt(VGS−Vth−VDS)`

### 6.3 Inputs ต่อคู่

- jfet fixed: VDD, VGG(≥0), RD, RG, IDSS, VP; self: VDD, RD, RS, RG, IDSS, VP;
  divider: VDD, R1, R2, RD, RS, IDSS, VP
- dmosfet fixed: VDD, VG(มีเครื่องหมาย), RD, RG, IDSS, VP; self/divider เหมือน JFET
- emosfet fixed: VDD, VG, RD, RG, VT, K; divider: VDD, R1, R2, RD, RS, VT, K;
  feedback: VDD, RD, RG, VT, K
- กฎ: VDD, RD, RS, RG, R1, R2 > 0; IDSS > 0; VP < 0; VGG ≥ 0; VT > 0; K > 0; ตัวเลข finite
- หน่วย K: µA/V², mA/V², A/V²

### 6.4 UI

- `/` รับ `?device=&mode=`; default JFET self (เหมือนเดิม), device อื่น default mode ของ device
- สองแถบเลือก: ชนิด FET และวงจร (แสดงเฉพาะที่รองรับ)
- การ์ดวงจร: partial `_circuit_<mode>.html` + `_symbol_<device>.html`
  (JFET: ลูกศรเกตชนแชนเนล; MOSFET: แผ่นเกตแยกจากแชนเนล, d-MOSFET แชนเนลทึบ,
  e-MOSFET แชนเนลขาด 3 ท่อน, ลูกศรบอก N-channel; feedback: RG จากเดรนมาเกต, ซอร์สลงกราวด์)
- ผลลัพธ์: ID, VGS, VDS, VG, VD, VS, VDS(sat) (ป้าย VGS−VP หรือ VGS−VT), gm, PD
  + provenance (model + เงื่อนไข VDS ≥ VDS(sat)) + การ์ดสมการและเหตุผล
- กราฟ transfer: เส้นอุปกรณ์ (parabola ตามชนิด), เส้น bias (fixed=เส้นตั้ง; self/divider/feedback
  เป็นเส้นเอียงตามความสัมพันธ์วงจร), จุด Q, แกนตามชนิด device
- กราฟ output: family ของ VGS 4–5 เส้น (รวม VGS ของ Q), load line (0,VDD/(RD+RS))→(VDD,0),
  เส้นประ VDS(sat), จุด Q
- RG note: อุดมคติ IG = 0 ⇒ ไม่มีแรงดันตกคร่อม RG (DC), ส่งผลต่ออินพุตอิมพีแดนซ์เท่านั้น

### 6.5 ไฟล์

- แก้: `jfet_bias/{solver,validation,regions,charts,formatting,app}.py`,
  `templates/index.html`, `templates/_circuit_{fixed,self,divider}.html`,
  `static/{app.js,style.css}`, tests, `tools/check_assignment_cases.py`,
  `docs/validation.md`, `README.md`, `AGENTS.md`
- เพิ่ม: `jfet_bias/explain.py`, `templates/_circuit_feedback.html`,
  `templates/_symbol_{jfet,dmosfet,emosfet}.html`, test fixtures EE01–EE09

## 7. Approaches considered

1. **ขยาย solver เดิมด้วย generic quadratic ต่อ device** (เลือก) — เพิ่ม device/mode ใน структуруเดิม
   ใช้ `_roots` เดิม, charts/regions ตรวจ `device`; เสี่ยงต่ำและคงเทสต์ JFET เดิมได้
2. Rewrite เป็น symbolic solver — ยืดหยุ่นแต่เกินความจำเป็นและตรวจสอบยาก
3. แยก solver ต่อ device — ซ้ำโค้ด triode/filter และเสี่ยงผลไม่ตรงกัน

## 8. Testing

- unittest เดิม 37 เคสต้องผ่าน (อัปเดต API validation/fields ตามคู่ device×mode)
- เพิ่ม fixture: EE01–EE09 ตรงกับমือ/สมการ ( valores ใน plan), cutoff e-MOSFET (VG < VT),
  d-MOSFET VGS>0, feedback root selection (4 mA ไม่ใช่ 6.25 mA), JFET gate_forward ยังอยู่,
  ohmic JFET J5 ไม่เปลี่ยน, e-MOSFET divider/triode, validation VT/K/units, charts bounds/Q,
  regions ข้อความตาม device, app POST ต่อคู่, explain มีสมการและตัวเลข
- `tools/check_assignment_cases.py`: คาดหวังจากสมการในไฟล์เอง, parse HTML จาก Flask test client,
  ตรวจ EE01–EE09 + model-limit (EE07 VG=1 → cutoff, JFET forward error), สรุป PASS

## 9. Calls left to builder

- ชื่อคีย์/ป้ายข้อความไทยในรายละเอียดให้สอดคล้องแผน; ค่าตัวเลขที่ plan ระบุถือเป็นข้อผูกมัด
- รายละเอียดการจัดวาง SVG/กราฟให้อ่านง่าย (ไม่บังคับพิกัดตายตัว นอกจากข้อกำหนดเชิงสัญลักษณ์)
