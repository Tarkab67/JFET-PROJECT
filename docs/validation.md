# Validation — ตรวจผลกับสมการ (Lab 06: EE01–EE09)

เอกสารนี้บันทึกการตรวจผลของ **FET Bias & Q-Point Analyzer** กับสมการในตำรา
โดยยึดรูปแบบ **Case → Expected → Observed → PASS/FAIL** และครอบคลุม rubric ของใบงาน Lab 06:
Coverage, Equation Consistency, Graphical Q-point, Sensitivity และ Model Limits

| รายการ | ค่า |
|--------|-----|
| วันที่ตรวจ | 2026-12-22 |
| Branch / โค้ดที่ตรวจ | `lab06-fet-analyzer` (design doc + plan ใน `docs/superpowers/`) |
| แอป | Flask 3.1.3, Python 3.14.0 (`.venv`), Chart.js 4.4.4 (vendored) |
| วิธีรันซ้ำ | `.venv\Scripts\python tools\check_assignment_cases.py` |
| ผลรวม | **12/12 PASS** (EE01–EE09 + M1–M3) และ **unittest 105 tests OK** |

**นิยาม**

- **Expected** = ค่าที่คำนวณจากสมการในตำรา (เขียนสมการไว้ในแต่ละข้อ) ไม่ได้ลอกจากแอป
- **Observed** = ตัวเลขที่หน้าเว็บแสดงจริง (อ่านจาก HTML ที่ Flask ส่งกลับ)
- **PASS** = คลาดเคลื่อนไม่เกิน 0.6 % ซึ่งเกิดจากการปัดเป็น 3 ตัวเลขนัยสำคัญของ UI
  (`jfet_bias/formatting.py`)
- สคริปต์ `tools/check_assignment_cases.py` คำนวณ Expected ด้วยสมการที่เขียนแยกไว้เอง
  (ไม่เรียก `jfet_bias/solver.py`) แล้ว parse Observed จาก HTML จริง → ถ้าโค้ดมีบั๊ก
  ร่วมกับตัวคำนวณ จะตรวจไม่เจอ แต่จะเห็นเป็น FAIL
- กราฟและสมการที่แสดงในหน้าเว็บมาจาก `solve()` ชุดเดียวกัน (`charts.py`, `explain.py`)

---

## 1. Coverage — EE01–EE09

| Case | FET · วงจร | อินพุตหลัก | Expected (สมการ) | Observed (หน้าเว็บ) | ผล |
|------|------------|------------|-------------------|---------------------|-----|
| EE01 | JFET · Fixed | VDD 15 V, VGG 2 V, RD 2 kΩ, RG 1 MΩ, IDSS 8 mA, VP −4 V | ID 2 mA, VGS −2 V, VDS 11 V, VDS(sat) 2 V, gm 2 mA/V | 2 mA, −2 V, 11 V, VD 11 V, VS 0 V, 2 V, 2 mA/V · saturation | **PASS** |
| EE02 | JFET · Self | VDD 15 V, RD 2 kΩ, RS 1 kΩ, RG 1 MΩ, IDSS 8 mA, VP −4 V | ID 2 mA, VGS −2 V, VDS 9 V, VD 11 V, VS 2 V, gm 2 mA/V | 2 mA, −2 V, 9 V, VD 11 V, VS 2 V, 2 V, 2 mA/V · saturation | **PASS** |
| EE03 | JFET · Divider | VDD 15 V, RD 1 kΩ, RS 1 kΩ, R1 400 kΩ, R2 100 kΩ, IDSS 8 mA, VP −4 V | VG 3 V, ID 4.127 mA, VGS −1.127 V, VDS 6.746 V, VD 10.873 V, VS 4.127 V, VDS(sat) 2.873 V | 4.13 mA, −1.13 V, 6.75 V, VG 3 V, VD 10.9 V, VS 4.13 V, 2.87 V, gm 2.87 mA/V · saturation | **PASS** |
| EE04 | d-MOSFET · Fixed | VDD 15 V, RD 0.5 kΩ, RS 0, IDSS 8 mA, VP −4 V, VG +1 V | ID 12.5 mA, VGS +1 V, VDS 8.75 V, VDS(sat) 5 V, gm 5 mA/V | 12.5 mA, 1 V, 8.75 V, 5 V, 5 mA/V · saturation + info enhancement | **PASS** |
| EE05 | d-MOSFET · Self | VDD 15 V, RD 2 kΩ, RS 1 kΩ, RG 1 MΩ, IDSS 8 mA, VP −4 V | ID 2 mA, VGS −2 V, VDS 9 V | 2 mA, −2 V, 9 V, VD 11 V, VS 2 V · saturation | **PASS** |
| EE06 | d-MOSFET · Divider | VDD 15 V, RD 0.5 kΩ, RS 0.2 kΩ, R1 400 kΩ, R2 100 kΩ, IDSS 8 mA, VP −4 V | VG 3 V, ID 11.266 mA, VGS 0.7468 V, VDS 7.114 V, VD 9.367 V, VS 2.253 V, VDS(sat) 4.747 V | 11.3 mA, 747 mV, 7.11 V, VG 3 V, VD 9.37 V, VS 2.25 V, 4.75 V · saturation + info enhancement | **PASS** |
| EE07 | e-MOSFET · Fixed | VDD 15 V, RD 2 kΩ, RS 0, VT 2 V, K 1 mA/V², VG +4 V | ID 4 mA, VGS 4 V, VDS 7 V, VDS(sat) 2 V, gm 4 mA/V, PD 28 mW | 4 mA, 4 V, 7 V, 4 V, 2 V, 4 mA/V, 28 mW · square-law saturation | **PASS** |
| EE08 | e-MOSFET · Divider | VDD 15 V, RD 2 kΩ, RS 0.5 kΩ, R1 200 kΩ, R2 100 kΩ, VT 2 V, K 0.5 mA/V² | VG 5 V, ID 2 mA, VGS 4 V, VDS 10 V, VD 11 V, VS 1 V, VDS(sat) 2 V | 2 mA, 4 V, 10 V, VG 5 V, VD 11 V, VS 1 V, 2 V, gm 2 mA/V · saturation | **PASS** |
| EE09 | e-MOSFET · Feedback | VDD 12 V, RD 2 kΩ, RS 0, RG 1 MΩ (เกตต่อเดรน), VT 2 V, K 1 mA/V² | ID 4 mA, VGS = VD = VDS 4 V, VG 4 V, VS 0 V, VDS(sat) 2 V, gm 4 mA/V | 4 mA, VG 4 V, VD 4 V, VDS 4 V, 2 V, 4 mA/V · saturation + RG note (IG = 0) | **PASS** |

**เหตุผลการเลือกค่าของ EE01 และ EE05** (ใบงานเปิดให้เลือกเอง):

- **EE01** ใช้ค่าเดียวกับ Lab 5: VGG 2 V → VGS = −VGG = −2 V = VP/2 → ID = IDSS(1 − 0.5)² = 2 mA,
  VDS = 15 − 2 mA × 2 kΩ = 11 V ≥ VDS(sat) 2 V — เป็นจุดอ้างอิงที่ตรวจย้อนหลังได้
- **EE05** ใช้ชุดค่าเดียวกับ EE02: d-MOSFET ในย่าน depletion (VGS ≤ 0) ใช้สมการ Shockley
  รูปเดียวกับ JFET ดังนั้น VGS = −2 V → ID = 2 mA, VDS = 9 V และได้ info banner ว่าเป็นโซน depletion

---

## 2. Equation Consistency — อย่างน้อย 3 ตัวอย่าง ครอบคลุม 3 ตระกูล

### 2.1 JFET Self-Bias (EE02) — Shockley + VGS = −ID·RS

```
VGS = -ID*RS = -ID (mA) * 1 kΩ = -ID  [V]
ID  = IDSS(1 - VGS/VP)^2 = 8(1 - (-ID)/(-4))^2 = 8(1 - ID/4)^2
    → 8(1 - ID/2 + ID^2/16) = ID
    → 0.5 ID^2 - 5 ID + 8 = 0  →  ID^2 - 10 ID + 16 = 0
    → ID = 2 mA หรือ ID = 8 mA   (รากที่ใช้: 2 mA — ดูข้อ 3.1)
VGS = -2 V
VD  = VDD - ID*RD  = 15 - 2*2 = 11 V
VS  = ID*RS        = 2*1    = 2 V
VDS = VD - VS      = 9 V
VDS(sat) = VGS - VP = -2 - (-4) = 2 V   →  9 V ≥ 2 V  ⇒ saturation
gm  = 2*sqrt(IDSS*ID)/|VP| = 2*sqrt(8*2)/4 = 2 mA/V
PD  = ID*VDS = 2*9 = 18 mW
```

Observed: `ID 2 mA, VGS −2 V, VDS 9 V, VG 0 V, VD 11 V, VS 2 V, VDS(sat) 2 V, gm 2 mA/V` → **ตรงทุกค่า PASS**

### 2.2 d-MOSFET Fixed Bias (EE04) — Shockley ใช้ได้ทั้ง VGS ลบและบวก

```
VGS = VG = +1 V  (MOSFET: เกตหุ้มฉนวน IG = 0, fixed bias ตั้งค่าได้ทั้งสองเครื่องหมาย)
ID  = IDSS(1 - VGS/VP)^2 = 8(1 - 1/(-4))^2 = 8(1.25)^2 = 12.5 mA   (> IDSS ได้)
VDS = VDD - ID*RD = 15 - 12.5*0.5 = 8.75 V
VDS(sat) = VGS - VP = 1 - (-4) = 5 V   →  8.75 V ≥ 5 V  ⇒ saturation
gm  = 2*sqrt(IDSS*ID)/|VP| = 2*sqrt(8*12.5)/4 = 5 mA/V
PD  = 12.5*8.75 = 109.375 mW
```

Observed: `ID 12.5 mA, VGS 1 V, VDS 8.75 V, VG 1 V, VD 8.75 V, VS 0 V, VDS(sat) 5 V, gm 5 mA/V` → **ตรงทุกค่า PASS**
พร้อม info banner `dmosfet_enhancement` (VGS > 0 > IDSS ตาม Shockley ไม่ใช่ error)

### 2.3 e-MOSFET Voltage Divider (EE08) — Square-law + VG จาก R1/R2

```
VG  = VDD*R2/(R1 + R2) = 15*100/(200 + 100) = 5 V
VGS = VG - ID*RS = 5 - 0.5*ID   (ID เป็น mA, RS = 0.5 kΩ)
ID  = K(VGS - VT)^2 = 0.5(5 - 0.5 ID - 2)^2 = 0.5(3 - 0.5 ID)^2
    → 0.5(9 - 3 ID + 0.25 ID^2) = ID
    → 0.125 ID^2 - 2.5 ID + 4.5 = 0  →  ID^2 - 20 ID + 36 = 0
    → ID = 2 mA หรือ ID = 18 mA   (รากที่ใช้: 2 mA — ดูข้อ 3.2)
VGS = 5 - 0.5*2 = 4 V   (> VT = 2 V ✓)
VS  = ID*RS = 2*0.5 = 1 V ;  VD = 15 - 2*2 = 11 V ;  VDS = 11 - 1 = 10 V
VDS(sat) = VGS - VT = 4 - 2 = 2 V   →  10 V ≥ 2 V  ⇒ saturation
gm  = 2*sqrt(K*ID) = 2*sqrt(0.5*2) = 2 mA/V
```

Observed: `ID 2 mA, VGS 4 V, VDS 10 V, VG 5 V, VD 11 V, VS 1 V, VDS(sat) 2 V, gm 2 mA/V` → **ตรงทุกค่า PASS**

### 2.4 e-MOSFET Drain-Feedback (EE09) — Square-law + VGS = VD = VDD − ID·RD

```
IG = 0 อุดมคติ ⇒ ไม่มีแรงดันตกคร่อม RG ⇒ VG = VD
RS = 0 (ซอร์สกราวด์) ⇒ VGS = VG = VD = VDD - ID*RD = 12 - 2*ID
ID = K(VGS - VT)^2 = 1*(12 - 2 ID - 2)^2 = (10 - 2 ID)^2
   → 4 ID^2 - 41 ID + 100 = 0
   → ID = (41 ± sqrt(1681 - 1600))/8 = (41 ± 9)/8 = 4 mA หรือ 6.25 mA
รากที่ใช้: ID = 4 mA  → VGS = VD = VDS = 12 - 2*4 = 4 V  (ราก 6.25 mA ถูกทิ้ง — ดูข้อ 3.3)
VDS(sat) = VGS - VT = 4 - 2 = 2 V  →  4 V ≥ 2 V  ⇒ saturation
ตรวจสมการอุปกรณ์: K(VGS - VT)^2 = 1*(4 - 2)^2 = 4 mA ✓
gm = 2*sqrt(1*4) = 4 mA/V
```

Observed: `ID 4 mA, VGS 4 V, VDS 4 V, VG 4 V, VD 4 V, VS 0 V, VDS(sat) 2 V, gm 4 mA/V` → **ตรงทุกค่า PASS**
และหน้าเว็บแสดงหมายเหตุ RG ว่า `IG = 0 ⇒ ไม่มีแรงดันตกคร่อม RG จึงได้ VG = VD`

---

## 3. การเลือกรากทางฟิสิกส์ (Physical Root)

ตัวกรองใน `jfet_bias/solver.py`: รับเฉพาะรากที่ **ID ≥ 0**, **VGS > threshold** (VP หรือ VT),
**JFET ต้องมี VGS ≤ 0** และ **VDS ≥ VDS(sat) = VGS − threshold** (saturation)
ถ้าไม่มีรากผ่าน saturation จะลอง quadratic ของโซน ohmic (`ID = kt[2(VGS−Vth)VDS − VDS²]`)
โดยรับเฉพาะ `0 ≤ VDS ≤ VDS(sat)` ก่อน ถ้ายังไม่พบจึงรายงาน error

| Case | Quadratic (ID เป็น mA) | รากทั้งสอง | รากที่ถูกทิ้งเพราะ | รากที่ใช้ |
|------|------------------------|------------|--------------------|-----------|
| EE02 JFET self | ID² − 10 ID + 16 = 0 | 2, 8 mA | 8 mA → VGS = −8 V < VP (−4 V) และ VDS = 15 − 8×3 = −9 V | **2 mA** |
| EE03 JFET divider | ID² − 16 ID + 49 = 0 | 4.127, 11.873 mA | 11.873 mA → VGS = 3 − 11.873 = −8.873 V < VP (−4 V) | **4.127 mA** |
| EE06 d-MOSFET divider | ID² − 120 ID + 1225 = 0 | 11.266, 108.734 mA | 108.734 mA → VGS = 3 − 0.2×108.734 = −18.75 V < VP | **11.266 mA** |
| EE08 e-MOSFET divider | ID² − 20 ID + 36 = 0 | 2, 18 mA | 18 mA → VGS = 5 − 0.5×18 = −4 V < VT (2 V) | **2 mA** |
| EE09 e-MOSFET feedback | 4 ID² − 41 ID + 100 = 0 | 4, 6.25 mA | 6.25 mA → VGS = 12 − 2×6.25 = −0.5 V < VT (2 V) | **4 mA** |

**EE03 — VG ไม่เท่ากับ VGS ของ Q:** VG = 15×100/(400+100) = 3 V แต่ Q มี ID = 4.127 mA
⇒ VS = ID·RS = 4.127 V ⇒ VGS = VG − VS = 3 − 4.127 = −1.127 V (ไม่ใช่ 3 V)
ตรวจ saturation: VDS = 15 − 4.127×(1+1) = 6.746 V ≥ VDS(sat) = −1.127 − (−4) = 2.873 V ✓
ดังนั้นราก 4.127 mA เป็น physical root ที่ใช้ได้ (ไม่ใช่ 11.873 mA ที่ทำให้ VGS หลุด cutoff)

**EE09 — ทำไมไม่ใช่ 6.25 mA:** ราก 6.25 mA ให้ VGS = VD = −0.5 V ซึ่งต่ำกว่า VT = 2 V
อุปกรณ์จะดับ (ไม่สามารถมีกระแส 6.25 mA) — แอปจึงเลือก 4 mA ที่ทำให้ VGS = 4 V > VT
และ VDS = 4 V ≥ VDSsat = 2 V

---

## 4. Graphical Q-point — กราฟต้องตรงกับตัวเลข

กราฟทั้งสองสร้างจาก `build_chart_data(op, bias)` ใน `jfet_bias/charts.py` โดยใช้ `op` ชุดเดียวกับตาราง
และชุดทดสอบ `jfet_bias/tests/test_charts.py` ตรวจว่าจุด Q อยู่บนเส้นอุปกรณ์/ไบแอส/โหลดไลน์จริง

| Case | Transfer (ID–VGS) | Bias line บนกราฟ transfer | Output (ID–VDS) | Load line | เส้น VDS(sat) |
|------|-------------------|----------------------------|------------------|-----------|----------------|
| EE02 | ช่วง VGS −4 ถึง 0.5 V, Q = (−2 V, 2 mA) อยู่บนพาราโบลา Shockley | VGS = −ID·RS ผ่าน (0, 0) และ Q | Q = (9 V, 2 mA) อยู่บนเส้น VGS = −2 V ของ family | (0, 5 mA) → (15 V, 0) | 2 V |
| EE04 | ช่วง VGS −4 ถึง 2 V, Q = (1 V, 12.5 mA) อยู่บนเส้นโค้งต่อเนื่องฝั่ง VGS > 0 | เส้นตั้ง VGS = 1 V ผ่าน Q | Q = (8.75 V, 12.5 mA) อยู่บนเส้น VGS = 1 V | (0, 30 mA) → (15 V, 0) | 5 V |
| EE08 | Q = (4 V, 2 mA) บนพาราโบลา Square-law (เริ่มที่ VT = 2 V) | VGS = VG − ID·RS ผ่าน (5 V, 0) และ Q | Q = (10 V, 2 mA) อยู่บนเส้น VGS = 4 V | (0, 6 mA) → (15 V, 0) | 2 V |
| EE09 | ช่วง VGS 0–5 V, Q = (4 V, 4 mA) | VGS = VD = VDD − ID·RD ผ่าน (12 V, 0) และ Q | Q = (4 V, 4 mA) อยู่บนเส้น VGS = 4 V | (0, 6 mA) → (12 V, 0) (RS = 0) | 2 V |

- แกน transfer ใช้ขอบเขตจาก JSON (`x_min`, `x_max`, `y_max`) ไม่ hardcode — EE04 แสดงต่อถึง VGS = +2 V
  และ e-MOSFET เริ่มเส้นโค้งที่ VT (ไม่วาด parabola ฝั่ง VGS < VT เป็นค่าลบ)
- family ของ output มี 4–5 เส้น รวม VGS ของ Q เสมอ: EE04 มี VGS = −3, −2, 0, 1, 2 V;
  EE09 มี VGS = 2.5, 3, 3.5, 4 V
- `test_charts.py` ตรวจด้วยการ interpolate หาค่า ID บนเส้นโค้งที่ VGS/VDS ของ Q และตรวจว่า Q
  อยู่บน bias line/load line (ระยะเชิงเส้น) — ครอบคลุม EE02, EE04, EE07, EE08, EE09, J5 แบบ ohmic และกรณี cutoff

---

## 5. Sensitivity — เปลี่ยนค่าแล้วผลเปลี่ยนตามทฤษฎี

ตัวเลขทั้งหมดรันจาก `solve()` จริง (ค่า UI ปัด 3 ตัวเลขนัยสำคัญ)

### 5.1 EE02 — เปลี่ยน RS

| RS | ID | VGS | VDS | VDS(sat) | gm | โซน |
|----|----|-----|-----|----------|----|-----|
| 750 Ω | 2.41 mA | −1.81 V | 8.38 V | 2.19 V | 2.19 mA/V | saturation |
| 1 kΩ (ค่าใบงาน) | 2 mA | −2 V | 9 V | 2 V | 2 mA/V | saturation |
| 1.25 kΩ | 1.72 mA | −2.15 V | 9.42 V | 1.85 V | 1.85 mA/V | saturation |

RS มากขึ้น → ป้อนกลับลบ (source degeneration) มากขึ้น → ID ลดลง, VGS ติดลบมากขึ้น,
แรงดันตกคร่อม RD+RS ลดลง จึงมี VDS เหลือมากขึ้น

### 5.2 EE07 — เปลี่ยน VG (เทียบกับ VT = 2 V)

| VG | ผลลัพธ์ | หมายเหตุ |
|----|---------|----------|
| 2 V | cutoff: ID 0 A, VGS 2 V, VDS 15 V | VGS = VT พอดี → เข้าเงื่อนไข cutoff ไม่ใช้ Square-law |
| 3 V | 1 mA, VGS 3 V, VDS 13 V, VDS(sat) 1 V | saturation |
| 4 V (ค่าใบงาน) | 4 mA, VGS 4 V, VDS 7 V, VDS(sat) 2 V | saturation |
| 5 V | ohmic 6.75 mA, VGS 5 V, VDS 1.5 V, VDS(sat) 3 V | VDS 1.5 < 3 ⇒ ใช้ triode model + warning ไม่ใช่ saturation |

### 5.3 EE08 — เปลี่ยน VT (K = 0.5 mA/V², VG = 5 V คงที่)

| VT | ID | VGS | VDS | VDS(sat) | โซน |
|----|----|-----|-----|----------|-----|
| 1.5 V | 2.51 mA | 3.74 V | 8.71 V | 2.24 V | saturation |
| 2 V (ค่าใบงาน) | 2 mA | 4 V | 10 V | 2 V | saturation |
| 2.5 V | 1.52 mA | 4.24 V | 11.2 V | 1.74 V | saturation |

VT สูงขึ้น → overdrive (VGS − VT) ลดลง → ID ลดลง และ VDS เหลือมากขึ้น

### 5.4 EE09 — เปลี่ยน RD (feedback line VGS = 12 − ID·RD)

| RD | ID | VGS = VD = VDS | VDS(sat) | gm | โซน |
|----|----|----------------|----------|----|-----|
| 1.5 kΩ | 5.15 mA | 4.27 V | 2.27 V | 4.54 mA/V | saturation |
| 2 kΩ (ค่าใบงาน) | 4 mA | 4 V | 2 V | 4 mA/V | saturation |
| 2.5 kΩ | 3.28 mA | 3.81 V | 1.81 V | 3.62 mA/V | saturation |

RD มากขึ้น → แรงดันตกคร่อม RD มากขึ้น → VGS = VD ลดลง → ID ลดลงตาม Square-law

### 5.5 EE02 — เปลี่ยน VDD (ตรวจขอบเขตโมเดล)

| VDD | ID | VGS | VDS | VDS(sat) | ผล |
|-----|----|-----|-----|----------|-----|
| 6 V | 1.69 mA | −1.69 V | 917 mV | 2.31 V | **ohmic** — Shockley ไม่ผ่าน VDS ≥ VDS(sat) → ใช้ triode + warning |
| 8 V | 2 mA | −2 V | 2 V | 2 V | saturation ที่ขอบพอดี + warning `saturation_boundary` |
| 15 V | 2 mA | −2 V | 9 V | 2 V | saturation ปกติ |

---

## 6. Model Limits — ขอบเขตแบบจำลองและ error

| กรณี | อินพุต | Expected (ทฤษฎี) | Observed (หน้าเว็บ) | ผล |
|------|--------|------------------|---------------------|-----|
| M1: e-MOSFET ต่ำกว่า VT | EE07 แต่ VG = 1 V (< VT 2 V) | VGS ≤ VT ⇒ ID = 0, VDS = VDD = 15 V; ไม่ใช้ Square-law | ID 0 A, VGS 1 V, VG 1 V, VD 15 V, VS 0 V · Cutoff + warning ระบุ `VT`; VDS(sat) = VGS − VT = −1 V | **PASS** |
| M2: JFET เกตไบแอสตรง | JFET divider VDD 15 V, R1 10 kΩ, R2 90 kΩ, RD 1.5 kΩ, RS 1 kΩ, IDSS 5 mA, VP −2 V | VG = 13.5 V ⇒ VGS > 0 → เกต-แชนเนลเป็นรอยต่อ pn (ไดโอด) ⇒ ไม่มีคำตอบในโมเดล | fatal banner: `VGS = … > 0: เกต-แชนเนลของ JFET เป็นรอยต่อ pn (ทำตัวเป็นไดโอด) …`; **ไม่มีตาราง/กราฟ** | **PASS** |
| M3: Shockley ใช้ไม่ได้ | EE02 แต่ VDD = 6 V | ราก Shockley (2 mA) ให้ VDS = 0 V < VDS(sat) ⇒ ต้องแก้ด้วย triode: 1500 ID² + ID − 0.006 = 0 ⇒ ID 1.6943 mA, VDS 0.9172 V, VGS −1.6943 V, gm 0.9172 mA/V | ID 1.69 mA, VGS −1.69 V, VDS 917 mV, VDS(sat) 2.31 V, gm 0.917 mA/V · region `ohmic` + warning `VDS = 917 mV < VDS(sat) = VGS − VP = 2.31 V ⇒ จุด Q อยู่โซน ohmic` | **PASS** |

**ข้อควรทราบเพิ่มเติม**

- `VDS(sat)` ของ e-MOSFET ใช้ `VGS − VT` (ป้ายในตารางและคำอธิบายเปลี่ยนตามชนิด FET) —
  เช่น M1 แสดง `VDS(sat) = VGS − VT = −1 V` ซึ่งติดลบตามนิยาม VGS − VT และไม่ใช่ error ของ solver
- กรณี cutoff เป็น Q-point ที่มีอยู่จริง (ID = 0) แอปจึงแสดงตารางตัวเลข 0 A พร้อม warning อธิบาย
  ไม่ใช่ fatal; ส่วน fatal (M2) และ field error (เช่น VP ≥ 0, VT ≤ 0, K ≤ 0, NaN/inf, พิมพ์ `2.2k`)
  จะไม่มีตารางและกราฟค้างจากผลเดิม
- d-MOSFET ที่ VGS > 0 (EE04, EE06) **ไม่ใช่** error — แสดง info banner ว่าเป็นฝั่ง enhancement
  และ ID = 12.5 mA > IDSS = 8 mA ได้ตาม Shockley
- JFET ที่ VGS = VP พอดี → cutoff (ID = 0) ไม่ใช้ Shockley ฝั่งลบ; e-MOSFET ที่ VGS = VT พอดี → cutoff
- JFET fixed bias ที่ VGG < 0 ถูกกันตั้งแต่ชั้น validation (`vgg_nonnegative`) เพราะ VGG คือขนาดแหล่งจ่ายลบ

---

## 7. วิธีทำซ้ำ (Reproduce)

```powershell
# 1) ตรวจอัตโนมัติ EE01–EE09 + model limits (12 กรณี ใช้ Flask test client ไม่ต้องเปิดเซิร์ฟเวอร์)
.venv\Scripts\python tools\check_assignment_cases.py

# 2) เก็บผลเป็น JSON (มีข้อความไทยครบ สำหรับแนบรายงาน)
.venv\Scripts\python tools\check_assignment_cases.py --json _tmp\cases.json

# 3) เทสต์หน่วยทั้งหมดของแอป
.venv\Scripts\python -m unittest discover -s jfet_bias/tests -t . -v
```

ผลที่ควรเห็น: `12/12 cases PASS` (exit code 0) และ `Ran 105 tests ... OK`

ตรวจด้วยมือในเบราว์เซอร์:

1. `python -m jfet_bias.app` → http://127.0.0.1:5000 (ค่าเริ่มต้น JFET · Self-bias)
2. แถบ **ชนิด FET** เลือก JFET / d-MOSFET / e-MOSFET แล้วเลือก **วงจรไบแอส** ที่รองรับ
3. ใส่ค่าตามตาราง EE01–EE09 ในข้อ 1 แล้วกด **คำนวณ** → ดูตัวเลข, การ์ด "สมการและเหตุผลของจุด Q",
   กราฟ ID–VGS (พร้อม bias line) และ ID–VDS (พร้อม DC load line และ VDS(sat))
4. ทดลองกรณีขอบเขต: e-MOSFET Fixed ตั้ง VG = 1 V → Cutoff; EE02 ตั้ง VDD = 6 V → ohmic warning;
   JFET Divider ตั้ง R1 = 10 kΩ, R2 = 90 kΩ (ค่าเริ่มต้น IDSS 5 mA, VP −2 V) → fatal banner

---

## 8. ข้อจำกัดที่ควรระบุในรายงาน

- UI ปัดเป็น 3 ตัวเลขนัยสำคัญ (เช่น EE03 แสดง `4.13 mA` จาก 4.127 mA, EE06 แสดง `747 mV` จาก 746.8 mV)
  — สคริปต์เทียบด้วยพิกัด 0.6 % จึงตัดสิน PASS/FAIL ได้โดยไม่ขึ้นกับการปัด
- ตัวแบบเป็น **DC ขนาดใหญ่** แบบอุดมคติ: Shockley / Square-law (saturation) และ triode quadratic (ohmic)
  ไม่ได้จำลองอุณหภูมิ ความคลาดเคลื่อนของอุปกรณ์, mobility degradation, หรือความถี่ (ไม่มี AC/small-signal)
- สมมติฐาน IG = 0: RG ไม่มีผลต่อ DC Q-point (มีผลต่ออินพุตอิมพีแดนซ์/การโหลด AC ซึ่งอยู่นอกขอบเขต)
- ค่า IDSS/VP หรือ K/VT ที่ใส่ต้องเป็นของอุปกรณ์ตัวเดียวกัน และโมเดลใช้ได้กับ n-channel ที่ระบุในใบงาน
- ระบบรองรับเฉพาะ 9 คู่ device×bias ตามใบงาน (เช่น ไม่มี e-MOSFET self-bias หรือ JFET feedback)
  — คู่ที่นอกเหนือจะถูก redirect กลับหน้าเริ่มต้นของ device นั้น
- การเลือกโซนใช้ตัวกรองเชิงพีชคณิต (ID ≥ 0, VGS > threshold, VDS ≥ VDS(sat)) ไม่ได้แก้สมการเชิงสัญลักษณ์
  ทั้งวงจร; ที่ขอบพอดี (เช่น VDS = VDS(sat)) ใช้พิกัด 1e-9 และแสดง warning `saturation_boundary`

---

## ภาคผนวก — ค่าเริ่มต้นของแบบฟอร์ม 9 คู่

| Device | Mode | ค่าเริ่มต้น (หน่วยตามฟอร์ม) | ผลโดยสังเขป |
|--------|------|------------------------------|--------------|
| jfet | fixed | VDD 15 V, VGG 1 V, RD 1.5 kΩ, RG 1 MΩ, IDSS 5 mA, VP −2 V | 1.25 mA, −1 V, 13.125 V · saturation |
| jfet | self | VDD 15 V, RD 1.5 kΩ, RS 1 kΩ, RG 1 MΩ, IDSS 5 mA, VP −2 V | 1.07 mA, −1.07 V, 12.3 V · saturation |
| jfet | divider | VDD 15 V, R1 200 kΩ, R2 18 kΩ, RD 1.5 kΩ, RS 1 kΩ, IDSS 5 mA, VP −2 V | 1.98 mA · saturation |
| dmosfet | fixed | VDD 15 V, VG 0 V, RD 1.5 kΩ, RG 1 MΩ, IDSS 5 mA, VP −2 V | 5 mA, 0 V · saturation |
| dmosfet | self | เหมือน jfet self | 1.07 mA · saturation |
| dmosfet | divider | เหมือน jfet divider | 1.98 mA · saturation |
| emosfet | fixed | VDD 15 V, VG 4 V, RD 2 kΩ, RG 1 MΩ, VT 2 V, K 1 mA/V² | EE07: 4 mA, 4 V, 7 V · saturation |
| emosfet | divider | VDD 15 V, R1 200 kΩ, R2 100 kΩ, RD 2 kΩ, RS 0.5 kΩ, VT 2 V, K 0.5 mA/V² | EE08: 2 mA, 4 V, 10 V · saturation |
| emosfet | feedback | VDD 12 V, RD 2 kΩ, RG 1 MΩ, VT 2 V, K 1 mA/V² | EE09: 4 mA, VGS = VD = VDS 4 V · saturation |

เทสต์ `jfet_bias/tests/test_solver.py`, `test_validation.py`, `test_regions.py`, `test_charts.py`,
`test_explain.py` และ `test_app.py` ตรวจค่าเหล่านี้และกรณีขอบเขตทั้งหมดโดยอัตโนมัติ
