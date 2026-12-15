# Validation — ตรวจผลที่รันกับสมการ

เอกสารนี้บันทึกการตรวจผลของ JFET Bias Calculator กับสมการในตำรา
โดยยึดรูปแบบ **Case → Expected → Observed → PASS/FAIL**

| รายการ | ค่า |
|--------|-----|
| วันที่ตรวจ | 2026-12-15 |
| Commit ที่ตรวจ | `276c6d0` + การแปลข้อความ error เป็นไทย (ก่อน commit รอบนี้) |
| แอป | Flask 3.1.3, Python 3.14.0 (`.venv`) |
| อุปกรณ์ทดสอบ J1–J5 | IDSS = 8 mA, VP = −4 V (k = IDSS/VP² = 0.5 mA/V²) |
| วิธีรันซ้ำ | `.venv\Scripts\python tools\check_assignment_cases.py` |
| ผลรวม | **6/6 PASS** (ไม่มี FAIL) |

**นิยาม**

- **Expected** = ค่าที่คำนวณจากสมการในตำรา (เขียนสมการไว้ในแต่ละข้อ) ไม่ได้ลอกจากแอป
- **Observed** = ตัวเลขที่หน้าเว็บแสดงจริง (อ่านจาก HTML ที่ Flask ส่งกลับ)
- **PASS** = คลาดเคลื่อนไม่เกิน 0.6 % ซึ่งเกิดจากการปัดเป็น 3 ตัวเลขนัยสำคัญของ UI
  (`jfet_bias/formatting.py`)
- สคริปต์ `tools/check_assignment_cases.py` คำนวณ Expected ด้วยสมการที่เขียนแยกไว้เอง
  (ไม่เรียก `jfet_bias/solver.py`) แล้ว parse Observed จาก HTML จริง → ถ้าโค้ดมีบั๊ก
  ร่วมกับตัวคำนวณ จะตรวจไม่เจอ แต่จะเห็นเป็น FAIL

---

## 1. ตารางเคสที่ต้องตรวจ (ยังไม่เฉลยตัวเลข)

| Case | อินพุตหรือเงื่อนไข | สิ่งที่ต้องตรวจ |
|------|--------------------|-----------------|
| J1 | IDSS = 8 mA, VP = −4 V, VGS = 0 V | ที่ VGS = 0, ID ต้องเท่ากับ IDSS |
| J2 | ใช้ IDSS, VP เดิม และ VGS = VP | กระแสที่ cutoff ควรเข้าใกล้ศูนย์ |
| J3 | ใช้ค่าเดิม, VGS = −2 V | แสดงการคำนวณด้วย Shockley และเปรียบเทียบกับโปรแกรม |
| J4 | VDD = 15 V, RD = 2 kΩ, RS = 1 kΩ, IDSS = 8 mA, VP = −4 V | คำนวณ Q-point, ตรวจ VGS = −ID·RS, VDS และ operating region |
| J5 | เปลี่ยนเฉพาะ VDD = 6 V จาก J4 | ตรวจว่าสมการ Shockley ได้หรือไม่; ต้องมี warning ถ้าไม่ผ่าน |
| J6 | กรณี VP ≥ 0 หรือ VGS > 0 | ตรวจ input validation / model limit และ error message ที่เหมาะสม |

หมายเหตุการบังคับเงื่อนไขด้วยวงจรจริง (แอปต้องมีวงจรครบทุกโหมด):

- J1 บังคับ VGS = 0 V ด้วย **fixed bias** ที่ VGG = 0 V (เพราะ VGS = −VGG) และเลือก
  RD = 1 kΩ เพื่อให้ VDS ยังอยู่ในโซนอิ่มตัว (ถ้าใช้ RD 2 kΩ จุด Q จะตกโซน ohmic
  แล้วไม่ได้ทดสอบ transfer model ตรง ๆ)
- J2 บังคับ VGS = VP ด้วย VGG = 4 V = |VP| → เข้าเงื่อนไข cutoff ของวงจร fixed bias
- J3 ใช้ VGG = 2 V → VGS = −2 V, RD = 2 kΩ

---

## 2. ผลการตรวจ (Expected → Observed → PASS/FAIL)

### J1 — VGS = 0 V ต้องได้ ID = IDSS · **PASS**

อินพุต: VDD 15 V, VGG 0 V, RD 1 kΩ, RG 1 MΩ, IDSS 8 mA, VP −4 V

**Expected (สมการ)**

```
VGS = -VGG = 0 V
ID  = IDSS(1 - VGS/VP)^2 = 8m(1 - 0/(-4))^2 = 8 mA          (= IDSS ✓)
VDS = VDD - ID*RD = 15 - 8m*1k = 7 V
VDS(sat) = VGS - VP = 0 - (-4) = 4 V  →  VDS 7 V ≥ 4 V  ⇒ โซนอิ่มตัว
gm  = 2*sqrt(IDSS*ID)/|VP| = 2*sqrt(8m*8m)/4 = 4 mA/V
PD  = ID*VDS = 8m*7 = 56 mW
```

**Observed (หน้าเว็บ)**

| ปริมาณ | ค่าที่แสดง | Expected |
|--------|-----------|----------|
| ID | 8 mA | 8 mA → **ตรง** |
| VGS | 0 V | 0 V → **ตรง** |
| VDS | 7 V | 7 V → **ตรง** |
| VDS(sat) = VGS − VP | 4 V | 4 V → **ตรง** |
| gm | 4 mA/V | 4 mA/V → **ตรง** |
| P_D | 56 mW | 56 mW → **ตรง** |
| Region | โซนอิ่มตัว (saturation) | saturation → **ตรง** |

แบนเนอร์ที่ขึ้น: *"VGS = 0 พอดี ⇒ ID = IDSS (กระแสสูงสุดของอุปกรณ์) — ไม่ใช่ error แต่ควรรู้ตัว"*
→ ตรงกับทฤษฎี (เป็นจุดสูงสุดของพาราโบลา จึงไม่ถือเป็น error)

---

### J2 — VGS = VP ต้องได้ ID ≈ 0 (cutoff) · **PASS**

อินพุต: VDD 15 V, VGG 4 V (= |VP|), RD 2 kΩ, RG 1 MΩ, IDSS 8 mA, VP −4 V

**Expected**

```
VGS = -VGG = -4 V = VP
ID  = IDSS(1 - VGS/VP)^2 = 8m(1 - 1)^2 = 0 A
VDS = VDD - ID*RD = 15 V   (ไม่มีกระแสไหล จึงไม่มีแรงดันตกคร่อม RD)
VDS(sat) = VGS - VP = 0 V
Region = cutoff
```

**Observed**

| ปริมาณ | ค่าที่แสดง | Expected |
|--------|-----------|----------|
| ID | 0 A | 0 → **ตรง** |
| VGS | −4 V | −4 V → **ตรง** |
| VDS | 15 V | 15 V → **ตรง** |
| VDS(sat) = VGS − VP | 0 V | 0 V → **ตรง** |
| gm | 0 A/V | 0 (ไม่มีกระแส) → **ตรง** |
| Region | cutoff | cutoff → **ตรง** |

แบนเนอร์: *"จุด Q อยู่โซน cutoff: VGS = −4 V ≤ VGS(off) = −4 V ⇒ ID = 0 ตาม Shockley"*

---

### J3 — VGS = −2 V (ครึ่งหนึ่งของ VP) · **PASS**

อินพุต: VDD 15 V, VGG 2 V, RD 2 kΩ, RG 1 MΩ, IDSS 8 mA, VP −4 V

**Expected**

```
VGS = -2 V   →  VGS/VP = (-2)/(-4) = 0.5
ID  = 8m(1 - 0.5)^2 = 8m*0.25 = 2 mA      (หนึ่งในสี่ของ IDSS)
VDS = 15 - 2m*2k = 11 V
VDS(sat) = -2 - (-4) = 2 V  →  11 V ≥ 2 V  ⇒ โซนอิ่มตัว
gm  = 2*sqrt(8m*2m)/4 = 2*4m/4 = 2 mA/V
PD  = 2m*11 = 22 mW
```

**Observed**

| ปริมาณ | ค่าที่แสดง | Expected |
|--------|-----------|----------|
| ID | 2 mA | 2 mA → **ตรง** |
| VGS | −2 V | −2 V → **ตรง** |
| VDS | 11 V | 11 V → **ตรง** |
| VDS(sat) | 2 V | 2 V → **ตรง** |
| gm | 2 mA/V | 2 mA/V → **ตรง** |
| P_D | 22 mW | 22 mW → **ตรง** |
| Region | โซนอิ่มตัว (saturation) | saturation → **ตรง** |

ไม่มีแบนเนอร์ (จุด Q ปกติ) — กราฟ ID–VGS แสดงจุด Q อยู่บนเส้นโค้งที่ VGS = −2 V พอดี

---

### J4 — Self-bias VDD 15 V · **PASS**

อินพุต: VDD 15 V, RD 2 kΩ, RS 1 kΩ, RG 1 MΩ, IDSS 8 mA, VP −4 V

**Expected** (หน่วย mA และ kΩ เพื่อให้ VGS เป็นโวลต์)

```
VGS = -ID*RS = -ID
ID  = 8(1 - (-ID)/(-4))^2 = 8(1 - ID/4)^2
    → ID^2 - 10ID + 16 = 0
    → ID = 2 mA หรือ ID = 8 mA          (สองราก — ดูวิธีเลือกรากในข้อ 3)
รากที่ใช้: ID = 2 mA
VGS = -2 V
VDS = 15 - 2*(2 + 1) = 9 V
VDS(sat) = -2 - (-4) = 2 V  →  9 V ≥ 2 V  ⇒ โซนอิ่มตัว
gm  = 2*sqrt(8m*2m)/4 = 2 mA/V
PD  = 2m*9 = 18 mW
```

**Observed**

| ปริมาณ | ค่าที่แสดง | Expected |
|--------|-----------|----------|
| ID | 2 mA | 2 mA → **ตรง** |
| VGS | −2 V | −2 V → **ตรง** |
| VDS | 9 V | 9 V → **ตรง** |
| VD | 11 V | 15 − 2m·2k = 11 V → **ตรง** |
| VS | 2 V | 2m·1k = 2 V → **ตรง** |
| VDS(sat) | 2 V | 2 V → **ตรง** |
| gm | 2 mA/V | 2 mA/V → **ตรง** |
| P_D | 18 mW | 18 mW → **ตรง** |
| Region | โซนอิ่มตัว (saturation) | saturation → **ตรง** |

ตรวจไขว้: VD − VS = 11 − 2 = 9 V = VDS ✓ และ VGS = VG − VS = 0 − 2 = −2 V ✓

---

### J5 — VDD 6 V: Shockley ใช้ไม่ได้ ต้องมี warning · **PASS**

อินพุต: เหมือน J4 แต่ VDD = 6 V

**Expected**

```
ขั้นที่ 1 — ลอง Shockley ก่อน: สมการไบแอสไม่เปลี่ยน → รากยังเป็น ID = 2 mA
          แต่ VDS = 6 - 2*(2+1) = 0 V  <  VDS(sat) = 2 V
          ⇒ สมมติฐานโซนอิ่มตัวผิด ใช้ Shockley ไม่ได้ (จุด Q ไม่ได้อยู่ในบริเวณนั้น)

ขั้นที่ 2 — แก้ด้วยโมเดลโซน ohmic (triode): ID = k[2(VGS - VP)VDS - VDS^2]
          k = IDSS/VP^2 = 8m/16 = 0.5 mA/V^2, VGS = -ID, VDS = 6 - 3ID
          1.5*ID^2 + ID - 6 = 0
          ID = (-1 + sqrt(1 + 36)) / 3 = 1.6943 mA
VDS = 6 - 3*1.6943 = 0.9172 V
VGS = -1.6943 V
VDS(sat) = -1.6943 + 4 = 2.3057 V  →  VDS 0.917 V ≤ 2.306 V ⇒ โซน ohmic (สอดคล้อง)
gm  = 2*k*VDS = 2*0.5m*0.9172 = 0.9172 mA/V
PD  = 1.6943m*0.9172 = 1.554 mW
```

**Observed**

| ปริมาณ | ค่าที่แสดง | Expected (ปัด 3 ตัวเลข) |
|--------|-----------|--------------------------|
| ID | 1.69 mA | 1.6943 mA → **ตรง** |
| VGS | −1.69 V | −1.6943 V → **ตรง** |
| VDS | 917 mV | 0.9172 V → **ตรง** |
| VDS(sat) | 2.31 V | 2.3057 V → **ตรง** |
| gm | 0.917 mA/V | 0.9172 mA/V → **ตรง** |
| P_D | 1.55 mW | 1.554 mW → **ตรง** |
| Region | โซน ohmic (triode) | ohmic → **ตรง** |
| โมเดลที่ใช้ | triode (ohmic) | triode → **ตรง** |

**Warning ที่ขึ้น (ตรงตามที่โจทย์ต้องการ):**

> VDS = 917 mV < VDS(sat) = VGS − VP = 2.31 V ⇒ จุด Q อยู่โซน ohmic (ไม่ใช่อิ่มตัว)
> ตัวเลขคำนวณด้วยโมเดลโซน ohmic และ gm = 2·k·VDS

→ แอปไม่ฝืนใช้ Shockley (ซึ่งจะให้ 2 mA, VDS 0 V ที่ขัดแย้งกันเอง) แต่เปลี่ยนโมเดล
และแสดงตัวเลขพร้อมแบนเนอร์อธิบาย

---

### J6 — Input validation / Model limit · **PASS**

| กรณี | อินพุต | ข้อความที่แอปแสดง | ทฤษฎีที่อ้างอิง | ผล |
|------|--------|--------------------|-----------------|-----|
| J6a | Self-bias, VP = +2 V | `VP = VGS(off) ของ n-channel JFET ต้องติดลบ (เช่น −2 V)` | n-channel JFET เป็น depletion mode; VGS(off) = VP ต้องติดลบเสมอ ค่าบวกคือ p-channel | **PASS** — ขึ้นใต้ช่อง VP, ไม่มีตาราง/กราฟ |
| J6b | Divider, R1 10 kΩ, R2 90 kΩ (VP −2 V, VDD 15 V) | `ERROR — ค่าที่ใส่ไม่สอดคล้องกับทฤษฎี` + `VGS = 7.600 V > 0: เกต-แชนเนลเป็นรอยต่อ pn (ทำตัวเป็นไดโอด) จึงต้องมี VGS ≤ 0 — โมเดลกำลังสองของ Shockley ใช้กับกรณีนี้ไม่ได้` | VG = 15·90/100 = 13.5 V ทำให้ VGS > 0 → เกต-แชนเนลไบแอสตรงเป็นไดโอด ไม่ใช่โซน depletion; สมการกำลังสองใช้ได้เฉพาะ VGS ≤ 0 | **PASS** — ไม่มีตัวเลข/กราฟใด ๆ ออกมา |

ตรวจเพิ่มว่า**ไม่มีผลลัพธ์ค้างจากครั้งก่อน**: ทั้ง J6a และ J6b ไม่มี `<table class="results">`
และไม่มี `<canvas>` (สคริปต์ตรวจให้อัตโนมัติ) — ตรงกับข้อกำหนด "อินพุตผิด ห้ามคำนวณ"

---

## 3. วิธีเลือกรากที่ถูกต้อง (Transfer & Self-Bias)

> ข้อกำหนด: ต้องมีอย่างน้อย 1 กรณี Transfer และ 1 กรณี Self-Bias
> พร้อมอธิบายว่าวิธีเลือกรากที่ถูกต้องอย่างไร

### 3.1 Self-Bias (J4) — quadratic มีสองราก

สมการที่ได้คือ

```
ID^2 - 10ID + 16 = 0   →   ID = 2 mA และ ID = 8 mA
```

แอปไม่ได้หยิบรากแรกที่เจอ แต่กรองด้วยเงื่อนไขทางฟิสิกส์ 4 ข้อ (โค้ดใน
`jfet_bias/solver.py`, ฟังก์ชัน `_solve_saturation`):

| เงื่อนไข | ราก 8 mA | ราก 2 mA |
|----------|----------|----------|
| 1. `0 ≤ ID ≤ IDSS` | 8 mA = IDSS (ขอบบนพอดี) → ผ่าน | 2 mA → ผ่าน |
| 2. `VGS ≤ 0` (ไม่ไบแอสตรงที่เกต) | VGS = −8 V → ผ่าน | VGS = −2 V → ผ่าน |
| 3. `VGS ≥ VP` (อุปกรณ์ต้องยังนำกระแส) | −8 V < −4 V → **ตก** (ล้ำเข้า cutoff) | −2 V ≥ −4 V → ผ่าน |
| 4. `VDS ≥ VDS(sat)` (Shockley ใช้ได้) | VDS = 15 − 8(3) = **−9 V** → **ตก** | 9 V ≥ 2 V → ผ่าน |

ราก 8 mA จึงถูกทิ้งเพราะขัดกับตัวแบบเอง (ถ้า ID = 8 mA จริง VGS = −8 V ซึ่งล้ำกว่า
VP ทำให้ JFET ดับ ไม่สามารถมีกระแส 8 mA ได้) และให้ VDS ติดลบซึ่งเป็นไปไม่ได้กับ
แหล่งจ่ายบวก ⇒ **รากที่ถูกต้องคือ 2 mA**

บนกราฟ ID–VGS รากทั้งสองคือจุดตัดของพาราโบลา Shockley กับเส้นไบแอส VGS = −ID·RS
สองจุด — จุดที่ใช้ได้คือจุดที่อยู่ในช่วง VGS ∈ [VP, 0] และ VDS ≥ VDS(sat)

### 3.2 Transfer model (J1–J3) — ไม่มีรากกำกวม แต่ตรวจช่วงที่สมการใช้ได้

- **J3** แทน VGS = −2 V ตรง ๆ ได้ค่าเดียว ID = 2 mA (ไม่ต้องเลือกราก)
  และตรวจว่า VDS = 11 V ≥ VDS(sat) = 2 V ก่อนจึงยอมรับว่าเป็นโซนอิ่มตัว
- **J1** ที่ VGS = 0 ให้ ID = IDSS = 8 mA ซึ่งเป็น **ขอบบน** ของเส้นโค้ง
  แอปยอมรับผลนี้ (ไม่ error) แต่ขึ้นแบนเนอร์ info เพราะเป็นกระแสสูงสุดของอุปกรณ์
- **J2** ที่ VGS = VP ให้ (1 − VGS/VP) = 0 → ID = 0 → จัดเป็น cutoff ไม่ใช่ error
  (แอปแสดงตัวเลข 0 พร้อมแบนเนอร์อธิบาย)

### 3.3 Triode model (J5) — เลือกรากด้วยช่วงที่ VDS ใช้ได้

สมการ triode เป็น quadratic เช่นกัน แต่มีสองราก:

```
1.5*ID^2 + ID - 6 = 0   →   ID = 1.6943 mA และ ID = -2.3610 mA
```

รากที่สองติดลบ (กระแสย้อนกลับ ไม่มีความหมายในวงจรนี้) จึงถูกตัดด้วยเงื่อนไข
`ID ≥ 0` ก่อน แล้วตรวจซ้ำว่า `0 ≤ VDS ≤ VGS − VP` (โค้ด: `if -1e-9 <= vds <= vds_sat + 1e-9`)
เพื่อไม่ให้ได้รากที่อยู่บนกิ่งลาดลง (VDS > VGS − VP) ซึ่งไม่ใช่บริเวณ ohmic จริง

ค่า k ที่ใช้: `k = IDSS/VP² = 8 m/16 = 0.5 mA/V²` (ไม่ใช่ `IDSS/|VP|`)

---

## 4. สรุปผล

| Case | สิ่งที่ตรวจ | Expected (ย่อ) | Observed (จากหน้าเว็บ) | ผล |
|------|-------------|----------------|-------------------------|-----|
| J1 | Transfer ที่ VGS = 0 | ID = 8 mA = IDSS, VDS 7 V | ID 8 mA, VDS 7 V, gm 4 mA/V | **PASS** |
| J2 | Transfer ที่ VGS = VP | ID = 0, VDS 15 V, cutoff | ID 0, VDS 15 V, cutoff | **PASS** |
| J3 | Transfer ที่ VGS = −2 V | ID = 2 mA, VDS 11 V | ID 2 mA, VDS 11 V | **PASS** |
| J4 | Self-bias VDD 15 V | ID = 2 mA, VGS −2 V, VDS 9 V | ตรงทุกค่า, saturation | **PASS** |
| J5 | Self-bias VDD 6 V | Shockley ใช้ไม่ได้ → triode 1.694 mA / 0.917 V + warning | 1.69 mA / 917 mV + warning ohmic | **PASS** |
| J6 | Input validation / model limit | ต้อง error และไม่ออกตัวเลข | ขึ้นข้อความทฤษฎี, ไม่มีตาราง/กราฟ | **PASS** |

**สรุป: 6/6 PASS — ไม่มีกรณี FAIL**

---

## 5. วิธีทำซ้ำ (Reproduce)

```powershell
# 1) ตรวจอัตโนมัติทั้ง 6 เคส (ใช้ Flask test client ไม่ต้องเปิดเซิร์ฟเวอร์)
.venv\Scripts\python tools\check_assignment_cases.py

# 2) เก็บผลเป็น JSON (มีข้อความไทยครบ สำหรับแนบรายงาน)
.venv\Scripts\python tools\check_assignment_cases.py --json _tmp\cases.json

# 3) เทสต์หน่วยทั้งหมดของแอป
.venv\Scripts\python -m unittest discover -s jfet_bias/tests -t . -v
```

ผลที่ควรเห็น: `6/6 cases PASS` (exit code 0) และ `Ran 37 tests ... OK`

ตรวจด้วยมือในเบราว์เซอร์ (ถ้าต้องการ screenshot ประกอบรายงาน):

1. `python -m jfet_bias.app` → http://127.0.0.1:5000
2. **Fixed bias**: VDD 15, VGG 0, RD 1, IDSS 8 mA, VP −4 → J1
3. **Fixed bias**: VGG 4 → J2 ; VGG 2 → J3 (RD 2 kΩ)
4. **Self-bias**: VDD 15, RD 2 kΩ, RS 1 kΩ, IDSS 8 mA, VP −4 → J4
5. เปลี่ยน VDD เป็น 6 → J5 (ต้องเห็นแบนเนอร์ ohmic)
6. ใส่ VP = 2 → J6a ; **Voltage-divider** R1 10 kΩ, R2 90 kΩ → J6b

## 6. ข้อจำกัดที่ควรระบุในรายงาน

- UI ปัดเป็น 3 ตัวเลขนัยสำคัญ เช่น J5 แสดง `1.69 mA` จากค่าจริง 1.6943 mA
  (สคริปต์เทียบด้วยพิกัด 0.6 % จึงตัดสิน PASS/FAIL ได้โดยไม่ขึ้นกับการปัด)
- ตัวแบบที่ใช้เป็น **DC ขนาดใหญ่** (Shockley / triode) ไม่ได้จำลองอุณหภูมิ
  ความคลาดของอุปกรณ์ หรือความถี่
- ค่า VP และ IDSS ที่ใส่ต้องเป็นของ JFET ตัวเดียวกัน (สคริปต์ใช้ 8 mA / −4 V ทุกเคส J1–J5)

---

## ภาคผนวก — ค่าเริ่มต้นของแอป 3 โหมด (จาก `jfet_bias/tests/test_solver.py`)

ตรวจไว้พร้อมกันในรอบเดียวกัน (ค่า IDSS 5 mA, VP −2 V):

| โหมด | อินพุต | ID | VGS | VDS | โซน |
|------|--------|----|-----|-----|-----|
| Self-bias | VDD 15, RD 1.5 kΩ, RS 1 kΩ | 1.0734 mA | −1.0734 V | 12.3166 V | saturation |
| Voltage divider | R1 200 kΩ, R2 18 kΩ, RD 1.5 kΩ, RS 1 kΩ | 1.98 mA | −0.7414 V | 10.0501 V | saturation |
| Fixed bias | VGG 1 V, RD 1.5 kΩ | 1.25 mA | −1 V | 13.125 V | saturation |

ค่าทั้งสามยืนยันด้วยเทสต์อัตโนมัติ (`test_solver.py`) และตรงกับที่คำนวณมือ
(ดูสมการใน design doc §9.1)
