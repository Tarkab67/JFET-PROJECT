# JFET Bias Calculator

เว็บแอปคำนวณและจำลองไบแอส JFET (n-channel) สำหรับวิชา comproEE
ผู้ใช้กำหนดค่าอินพุตของวงจรได้เองทุกตัว แล้วแอปจะแสดง **ตัวเลข**, **ภาพวงจร**,
**กราฟคุณลักษณะ** และถ้าค่าที่ใส่ทำให้ผลไม่สอดคล้องกับทฤษฎี จะขึ้น **error พร้อมเหตุผลทางทฤษฎี**
แทนที่จะฝืนแสดงตัวเลขที่ผิด

## โหมดวงจรที่รองรับ

| โหมด | อินพุต |
|------|--------|
| Self-bias | VDD, RD, RS, RG, IDSS, VP |
| Voltage divider | VDD, R1, R2, RD, RS, IDSS, VP |
| Fixed bias | VDD, VGG, RD, RG, IDSS, VP |

ผลลัพธ์: ID, VGS, VDS, VG, VD, VS, VDS(sat) = VGS − VP, gm, P_D
กราฟ: ID–VGS (พร้อมเส้นไบแอส/จุด Q) และ ID–VDS (เส้นโค้ง 4 ค่า VGS + DC load line + VDS(sat) + จุด Q)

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

ผลที่ควรเห็น: `Ran 37 tests ... OK`

### 6. ตรวจผลกับสมการ (validation ตามใบงาน)

```powershell
python tools\check_assignment_cases.py
```

สคริปต์นี้รันเคส J1–J6 ของใบงาน แล้วเทียบ **Expected** (คำนวณจากสมการในตัวสคริปต์เอง
ไม่เรียกใช้ solver ของแอป) กับ **Observed** (parse จาก HTML ที่แอปส่งกลับจริง)
ผลที่ควรเห็น: `6/6 cases PASS` (exit code 0) — รายละเอียดใน `docs/validation.md`

## วิธีใช้หน้าเว็บ

1. เลือกโหมดวงจรที่แถบด้านบน (Self-bias / Voltage-divider / Fixed bias)
2. ใส่ตัวเลขในช่อง แล้วเลือกหน่วยจากเมนู (Ω/kΩ/MΩ, µA/mA/A, V) — **ไม่ต้องพิมพ์ `k` หรือ `m` เอง**
3. กด **คำนวณ** → ดูตัวเลข, วงจร, กราฟ และจุด Q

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
VDD ≤ 0, ตัวต้านทาน ≤ 0, IDSS ≤ 0, VP ≥ 0, VGG < 0, ช่องว่าง/ไม่ใช่ตัวเลข,
หรือพิมพ์ `2.2k` ลงในช่องตัวเลข → ขึ้นข้อความใต้ช่องนั้น และไม่มีตาราง/กราฟค้างจากผลเก่า

**ระดับ 1b — ผลลัพธ์ที่แสดงไม่ได้ (fatal)**
`VGS > 0` (เกต-แชนเนลเป็นไดโอด โมเดล Shockley ใช้ไม่ได้) หรือไม่มีรากที่สมเหตุสมผล

**ระดับ 2 — นอกโซนอิ่มตัว (แสดงตัวเลขครบ + แบนเนอร์อธิบาย)**
- cutoff: `VGS ≤ VP` → ID = 0
- ohmic: `VDS < VGS − VP` → คำนวณด้วยโมเดล triode (`gm = 2·k·VDS`) ไม่ใช่ Shockley
- `VDS ≤ 0` และกรณี `VGS = 0` (ID = IDSS)

## โครงสร้างโปรเจกต์

```
JFET-PROJECT/
├── jfet_bias/
│   ├── solver.py        สมการ Shockley + triode, เลือกราก, ตรวจโซน
│   ├── validation.py    parse อินพุต, แปลงหน่วย, กฎระดับ 1
│   ├── regions.py       คำเตือนระดับ 2 พร้อมเหตุผลเชิงทฤษฎี
│   ├── charts.py        ข้อมูลกราฟ (V, mA)
│   ├── formatting.py    รูปแบบตัวเลข/หน่วย (3 ตัวเลขนัยสำคัญ)
│   ├── app.py           Flask routes (GET / , POST /calculate)
│   ├── templates/       index.html + SVG วงจร 3 โหมด
│   ├── static/          style.css, app.js, chart.umd.min.js (vendored)
│   └── tests/           unittest 37 เคส
├── docs/
│   ├── validation.md    ตรวจ J1–J6: Expected / Observed / PASS-FAIL + เหตุผลการเลือกราก
│   └── superpowers/     design doc + implementation plan
├── tools/
│   └── check_assignment_cases.py   รันเคส J1–J6 เทียบสมการอัตโนมัติ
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
- ข้อความ error/คำเตือนอยู่ที่ `validation.py` (`MESSAGES`) และ `regions.py`
- หน้าตา/เลย์เอาต์อยู่ที่ `templates/index.html` + `static/style.css`; กราฟอยู่ที่ `static/app.js`
- เพิ่มโหมดใหม่: เพิ่มใน `solver.py` (`MODES`, สมการ), `validation.py` (`FIELDS`), และเพิ่ม `templates/_circuit_<mode>.html`

## แก้ปัญหาที่พบบ่อย

| อาการ | วิธีแก้ |
|-------|---------|
| `'python' is not recognized` | ติดตั้ง Python จาก python.org แล้วติ๊ก "Add python.exe to PATH" |
| `ModuleNotFoundError: No module named 'flask'` | ยังไม่ติดตั้ง หรือยังไม่ activate venv → `python -m pip install -r requirements.lock` |
| เปิด http://127.0.0.1:5000 ไม่ได้ | ยังไม่รันแอป หรือพอร์ตชน (macOS: AirPlay Receiver) — ดูข้อความใน terminal |
| อยากให้เวอร์ชันไลบรารีตรงกับที่ทดสอบไว้ | ใช้ `python -m pip install -r requirements.lock` แทน `requirements.txt` |
| เปิด `templates/index.html` ตรง ๆ แล้วเห็น `{{ ... }}` ไม่มีกราฟ | ไม่ใช่บั๊ก — ต้องรัน `python -m jfet_bias.app` แล้วเข้าที่ http://127.0.0.1:5000 |
| ไฟล์ขึ้นเตือน LF/CRLF ตอน commit | มี `.gitattributes` บังคับ `eol=lf` แล้ว — ถ้าเห็นเตือนให้รัน `git add --renormalize .` ครั้งเดียว |
| กราฟไม่ขึ้น แต่ตัวเลขขึ้น | ไฟล์ `jfet_bias/static/chart.umd.min.js` หาย → `git checkout -- jfet_bias/static/chart.umd.min.js` |
| หน้าเว็บขึ้นสีเข้มกว่าที่ออกแบบ | เบราว์เซอร์เปิดโหมด dark/auto-dark อยู่ — ปิดแล้วหน้าจะเป็นโทนสว่าง |

## AI assistance

โค้ด สมการ และเอกสารชุดนี้สร้างโดย AI agent (DeepSeek V4.1 Flash ใน OpenCode)
ผู้ใช้ต้องตรวจสอบสมการกับสไลด์/ตำราของวิชา และรันเทสต์ + ทดลองในเบราว์เซอร์เองก่อนส่งงาน
