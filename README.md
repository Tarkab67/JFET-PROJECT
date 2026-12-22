# FET Bias & Q-Point Analyzer (Lab 06)

เว็บแอปคำนวณและจำลองไบแอส DC ของ **FET 3 ตระกูล** (n-channel JFET, d-MOSFET, e-MOSFET)
ครอบคลุมวงจรไบแอส 4 แบบ (Fixed, Self, Voltage-Divider, Drain-Feedback) รวม **9 คู่ device×bias
ตามใบงาน EE01–EE09** ผู้ใช้กำหนดค่าอินพุตของวงจรได้เองทุกตัว แล้วแอปจะแสดง **ตัวเลข**,
**ภาพวงจรพร้อมสัญลักษณ์เฉพาะชนิด FET**, **กราฟคุณลักษณะ 2 ใบ**, **การ์ดสมการและเหตุผลของจุด Q**
และถ้าค่าที่ใส่ทำให้ผลไม่สอดคล้องกับทฤษฎี จะขึ้น **error พร้อมเหตุผลทางทฤษฎี**
แทนที่จะฝืนแสดงตัวเลขที่ผิด

## Device × Bias ที่รองรับ

| Device | วงจรไบแอส | ช่องอินพุต | สมการอุปกรณ์ |
|--------|------------|------------|----------------|
| JFET | fixed, self, divider | VDD, RD, RG, IDSS, VP (+ VGG / RS / R1,R2 ตามโหมด) | Shockley `ID = IDSS(1 − VGS/VP)²` (saturation + triode) |
| d-MOSFET | fixed, self, divider | VDD, RD, RG, IDSS, VP (+ VG มีเครื่องหมาย / RS / R1,R2) | Shockley (ใช้ได้ทั้ง VGS ลบ, 0 และบวก) |
| e-MOSFET | fixed, divider, feedback | VDD, RD, RG, VT, K (+ VG / RS / R1,R2) | Square-law `ID = K(VGS − VT)²` (saturation + triode) |

- **JFET fixed** ใช้ `VGG` เป็นขนาดแหล่งจ่ายลบ (`VGS = −VGG`) — คงความหมายเดิมจาก Lab 5
- **MOSFET fixed** ใช้ `VG` มีเครื่องหมาย ตั้งค่าบวก/ลบได้
- **e-MOSFET feedback** ไม่มี RS (ซอร์สกราวด์) เกตต่อเดรนผ่าน RG: `IG = 0 ⇒ VG = VD ⇒ VGS = VDD − ID·RD`
- K เลือกหน่วยได้: `µA/V²`, `mA/V²`, `A/V²`

ผลลัพธ์: ID, VGS, VDS, VG, VD, VS, VDS(sat) (`VGS − VP` สำหรับ JFET/d-MOSFET หรือ `VGS − VT`
สำหรับ e-MOSFET), gm, P_D และสถานะโซน (saturation / ohmic / cutoff) พร้อมแบนเนอร์อธิบาย
กราฟ: ID–VGS (เส้นอุปกรณ์ + bias line + จุด Q) และ ID–VDS (family ของ VGS + DC load line + VDS(sat) + จุด Q)

## สิ่งที่ต้องติดตั้งก่อนใช้งาน

| ต้องมี | เวอร์ชันที่ทดสอบ | หมายเหตุ |
|--------|------------------|----------|
| Git | 2.x | ใช้ clone repo |
| Python | 3.10 ขึ้นไป (ทดสอบ 3.14) | ต้องมี `python` ใน PATH และมี `pip` |
| เบราว์เซอร์ | Chrome/Edge/Firefox รุ่นใหม่ | ใช้แสดงกราฟ Chart.js |
| อินเทอร์เน็ต | เฉพาะครั้งแรก | สำหรับ `pip install` (ตัว Chart.js เก็บมาใน repo แล้ว) |

**ไม่ต้องใช้:** Node.js / npm, ngspice, ฐานข้อมูล หรือ Docker

## วิธีโหลดไปใช้ต่อ (Clone & Setup)

### 1. Clone repo

```bash
git clone https://github.com/Tarkab67/JFET-PROJECT.git
cd JFET-PROJECT
```

### 2. สร้าง virtual environment

Windows (PowerShell / CMD):

```powershell
python -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. ติดตั้ง dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.lock
```

- `requirements.lock` = ชุดที่ pin ครบทุกตัว (Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, …)
  ใช้ตัวนี้ถ้าต้องการให้ได้เวอร์ชัน**เหมือนกับที่ผู้พัฒนาใช้ทดสอบ 100%**
- `requirements.txt` = เฉพาะ dependency ตรงของแอป (`Flask==3.1.3`) ใช้ได้เหมือนกัน
  แต่ถ้าอนาคตมี Flask รุ่นใหม่กว่า ก็ยังได้ 3.1.3 ตามที่ pin ไว้
- ไม่ต้องติดตั้ง Chart.js เพราะไฟล์ `jfet_bias/static/chart.umd.min.js` อยู่ใน repo แล้ว

### 4. รันแอป

```powershell
python -m jfet_bias.app
```

เปิดเบราว์เซอร์ที่ **http://127.0.0.1:5000**
(ถ้าพอร์ต 5000 ถูกใช้อยู่ ให้แก้ `port=` ท้ายไฟล์ `jfet_bias/app.py`)

> macOS: AirPlay Receiver จองพอร์ต 5000 ไว้ ถ้าเปิดไม่ขึ้นให้ปิด AirPlay Receiver
> (System Settings → General → AirDrop & Handoff) หรือเปลี่ยน `port=5001`

> ทางลัดถ้าไม่ activate venv: `.venv\Scripts\python -m jfet_bias.app`

### 5. รันเทสต์ (ไม่บังคับ แต่แนะนำ)

```powershell
python -m unittest discover -s jfet_bias/tests -t . -v
```

ผลที่ควรเห็น: `Ran 105 tests ... OK`

### 6. ตรวจผลกับสมการ (validation ตามใบงาน)

```powershell
python tools\check_assignment_cases.py
```

สคริปต์นี้รันเคส **EE01–EE09** และ model limits (M1–M3) ของใบงาน Lab 06 แล้วเทียบ
**Expected** (คำนวณจากสมการในตัวสคริปต์เอง ไม่เรียกใช้ solver ของแอป) กับ **Observed**
(parse จาก HTML ที่แอปส่งกลับจริง) ผลที่ควรเห็น: `12/12 cases PASS` (exit code 0) —
รายละเอียดใน `docs/validation.md`

## วิธีใช้หน้าเว็บ

1. เลือก **ชนิด FET** (JFET / d-MOSFET / e-MOSFET) จากแถบด้านบน — วงจรไบแอสจะเปลี่ยนเป็นแบบที่รองรับ
2. เลือก **วงจรไบแอส** (Fixed / Self / Voltage-divider / Drain-feedback ตามชนิด FET)
3. ใส่ตัวเลขในช่อง แล้วเลือกหน่วยจากเมนู (Ω/kΩ/MΩ, µA/mA/A, V, µA/V²·mA/V²·A/V²) — **ไม่ต้องพิมพ์ `k` หรือ `m` เอง**
4. กด **คำนวณ** → ดูตัวเลข, วงจร, การ์ดสมการและเหตุผล, กราฟ และจุด Q

### เปิดแอปให้ถูกวิธี (สำคัญ)

ต้องเปิดผ่าน Flask server เท่านั้น:

```powershell
python -m jfet_bias.app      # แล้วเปิด http://127.0.0.1:5000
```

**ห้าม double-click เปิด `jfet_bias/templates/index.html` ตรง ๆ** — ไฟล์นั้นเป็น Jinja
template ยังไม่ถูก render จะเห็น `{{ ... }}` ดิบ ๆ ไม่มีตัวเลข ไม่มีกราฟ (ไฟล์ static
ก็โหลดผ่าน Flask ไม่ได้ถ้าเปิดแบบ `file://`)

กราฟทำงานได้โดยไม่ต้องใช้เน็ต: `chart.umd.min.js` อยู่ใน repo แล้ว และข้อมูลกราฟ
ถูกคำนวณฝั่ง Python ฝังลงในหน้าเป็น JSON — ไม่มี CDN, ไม่มี npm, ไม่เรียก API ภายนอก
ถ้าเบราว์เซอร์ปิด JavaScript กราฟจะไม่ขึ้น แต่ตัวเลขในตารางยังอ่านได้ (เป็น HTML ธรรมดา)

## กฎ error 2 ระดับ

**ระดับ 1 — อินพุตผิดกติกา (ไม่คำนวณเลย)**
VDD ≤ 0, ตัวต้านทาน ≤ 0, IDSS ≤ 0, VP ≥ 0, VGG < 0, VT ≤ 0, K ≤ 0, ช่องว่าง/ไม่ใช่ตัวเลข,
NaN/inf หรือพิมพ์ `2.2k` ลงในช่องตัวเลข → ขึ้นข้อความใต้ช่องนั้น และไม่มีตาราง/กราฟค้างจากผลเก่า

**ระดับ 1b — ผลลัพธ์ที่แสดงไม่ได้ (fatal)**
`VGS > 0` ของ JFET (เกต-แชนเนลเป็นไดโอด โมเดล Shockley ใช้ไม่ได้) หรือไม่มีรากที่สมเหตุสมผล —
ไม่มีตัวเลข/กราฟใด ๆ ออกมา

**ระดับ 2 — นอกโซนอิ่มตัว (แสดงตัวเลขครบ + แบนเนอร์อธิบาย)**
- cutoff: JFET/d-MOSFET เมื่อ `VGS ≤ VP`; e-MOSFET เมื่อ `VGS ≤ VT` (หรือ `VDD ≤ VT` ในโหมด feedback) → ID = 0
- ohmic: `VDS < VGS − VP` (Shockley) หรือ `VDS < VGS − VT` (e-MOSFET) → คำนวณด้วยโมเดล triode
  (`gm = 2·k·VDS` หรือ `2·K·VDS`) ไม่ใช่สมการอิ่มตัว
- `VDS ≤ 0`, กรณี `VGS = 0` (ID = IDSS) และ d-MOSFET ที่ `VGS > 0` (โซน enhancement — info banner ไม่ใช่ error)

## โครงสร้างโปรเจกต์

```
JFET-PROJECT/
├── jfet_bias/
│   ├── solver.py        Shockley / Square-law / triode, เลือกราก physical, ตรวจโซน 3 ตระกูล
│   ├── validation.py    parse อินพุตต่อ (device, mode), แปลงหน่วย (รวม K), กฎระดับ 1
│   ├── regions.py       คำเตือนระดับ 2 ตามชนิด FET พร้อมเหตุผลเชิงทฤษฎี
│   ├── explain.py       การ์ด "สมการและเหตุผลของจุด Q" (สมการ → แทนค่า → ตรวจโซน/โหนด)
│   ├── charts.py        ข้อมูลกราฟ transfer/output (V, mA) + bias line/load line/VDS(sat)
│   ├── formatting.py    รูปแบบตัวเลข/หน่วย (3 ตัวเลขนัยสำคัญ รวม mA/V²)
│   ├── app.py           Flask routes (GET /?device=&mode= , POST /calculate)
│   ├── templates/       index.html, _circuit_{fixed,self,divider,feedback}.html,
│   │                    _symbol_{jfet,dmosfet,emosfet}.html
│   ├── static/          style.css, app.js, chart.umd.min.js (vendored)
│   └── tests/           unittest 105 เคส (solver, validation, regions, charts, explain, app)
├── docs/
│   ├── validation.md    ตรวจ EE01–EE09 + M1–M3: Expected/Observed/PASS + root selection +
│   │                    graphical Q-point + sensitivity + model limits
│   └── superpowers/     design doc + implementation plan
├── tools/
│   └── check_assignment_cases.py   รัน EE01–EE09 + M1–M3 เทียบสมการอัตโนมัติ
├── requirements.txt     dependency ตรง (pin เวอร์ชัน)
├── requirements.lock    ชุดเต็มที่ใช้ทดสอบ (pip install -r requirements.lock)
├── .gitattributes       บังคับ LF ทุก OS → ทุก clone ได้ไฟล์ bytes เดียวกัน
├── opencode.json        ตั้งค่า OpenCode plugin (ไม่เกี่ยวกับการรันแอป — ดูหมายเหตุ)
└── README.md
```

> **หมายเหตุ `opencode.json` / `.opencode/`** — เป็น config ของเครื่องมือที่ใช้พัฒนา
> (โฟลเดอร์ plugin `.opencode/superpowers/` ถูก `.gitignore` ไว้ จึงไม่มีใน repo)
> ถ้า clone ไปแล้วใช้ OpenCode จะเห็น path plugin ที่ไม่มีอยู่ — ไม่กระทบการรันแอปเลย
> ถ้าไม่ใช้ OpenCode ให้ลบ `opencode.json` ทิ้งได้ หรือปล่อยไว้ก็ไม่มีผลกับ Flask

## แก้ไข/พัฒนาต่อ

- สมการและกฎการเลือกโซนอยู่ที่ `jfet_bias/solver.py` — แก้แล้วต้องรันเทสต์ใน `jfet_bias/tests/test_solver.py`
- ข้อความ error/คำเตือนอยู่ที่ `validation.py` (`MESSAGES`) และ `regions.py`; คำอธิบายสมการอยู่ที่ `explain.py`
- หน้าตา/เลย์เอาต์อยู่ที่ `templates/index.html` + `static/style.css`; กราฟอยู่ที่ `static/app.js`
- เพิ่มคู่ device×mode ใหม่: เพิ่มใน `solver.py` (`DEVICE_MODES`, สมการ), `validation.py` (`FIELDS[(device, mode)]`),
  `tests/` และ (ถ้าต้องการวงจรใหม่) `templates/_circuit_<mode>.html`

## แก้ปัญหาที่พบบ่อย

| อาการ | วิธีแก้ |
|-------|--------|
| `'python' is not recognized` | ติดตั้ง Python จาก python.org แล้วติ๊ก "Add python.exe to PATH" |
| `ModuleNotFoundError: No module named 'flask'` | ยังไม่ติดตั้ง หรือยังไม่ activate venv → `python -m pip install -r requirements.lock` |
| เปิด http://127.0.0.1:5000 ไม่ได้ | ยังไม่รันแอป หรือพอร์ตชน (macOS: AirPlay Receiver) — ดูข้อความใน terminal |
| อยากให้เวอร์ชันไลบรารีตรงกับที่ทดสอบไว้ | ใช้ `python -m pip install -r requirements.lock` แทน `requirements.txt` |
| เปิด `templates/index.html` ตรง ๆ แล้วเห็น `{{ ... }}` ไม่มีกราฟ | ไม่ใช่บั๊ก — ต้องรัน `python -m jfet_bias.app` แล้วเข้าที่ http://127.0.0.1:5000 |
| เลือกโหมด Self-bias บน e-MOSFET ไม่ได้ | ตั้งใจ — ใบงาน Lab 06 รองรับ 9 คู่เท่านั้น (e-MOSFET มี fixed, divider, feedback) |
| ไฟล์ขึ้นเตือน LF/CRLF ตอน commit | มี `.gitattributes` บังคับ `eol=lf` แล้ว — ถ้าเห็นเตือนให้รัน `git add --renormalize .` ครั้งเดียว |
| กราฟไม่ขึ้น แต่ตัวเลขขึ้น | ไฟล์ `jfet_bias/static/chart.umd.min.js` หาย → `git checkout -- jfet_bias/static/chart.umd.min.js` |
| หน้าเว็บขึ้นสีเข้มกว่าที่ออกแบบ | เบราว์เซอร์เปิดโหมด dark/auto-dark อยู่ — ปิดแล้วหน้าจะเป็นโทนสว่าง |

## AI assistance

โค้ด สมการ และเอกสารชุดนี้สร้างโดย AI agent (DeepSeek V4.1 Flash ใน OpenCode)
ผู้ใช้ต้องตรวจสอบสมการกับสไลด์/ตำราของวิชา และรันเทสต์ + ทดลองในเบราว์เซอร์เองก่อนส่งงาน
