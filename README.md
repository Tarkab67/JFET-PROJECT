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
python -m pip install -r requirements.txt
```

`requirements.txt` มี только `flask` (ไม่ต้องติดตั้ง Chart.js เพราะอยู่ใน `jfet_bias/static/` แล้ว)

### 4. รันแอป

```powershell
python -m jfet_bias.app
```

เปิดเบราว์เซอร์ที่ **http://127.0.0.1:5000**
(ถ้าพอร์ต 5000 ถูกใช้อยู่ ให้แก้ `port=` ท้ายไฟล์ `jfet_bias/app.py`)

> ทางลัดถ้าไม่ activate venv: `.venv\Scripts\python -m jfet_bias.app`

### 5. รันเทสต์ (ไม่บังคับ แต่แนะนำ)

```powershell
python -m unittest discover -s jfet_bias/tests -t . -v
```

ผลที่ควรเห็น: `Ran 37 tests ... OK`

## วิธีใช้หน้าเว็บ

1. เลือกโหมดวงจรที่แถบด้านบน (Self-bias / Voltage-divider / Fixed bias)
2. ใส่ตัวเลขในช่อง แล้วเลือกหน่วยจากเมนู (Ω/kΩ/MΩ, µA/mA/A, V) — **ไม่ต้องพิมพ์ `k` หรือ `m` เอง**
3. กด **คำนวณ** → ดูตัวเลข, วงจร, กราฟ และจุด Q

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
│   ├── validation.md    คำนวณมือเทียบผลแอป 7 เคส
│   └── superpowers/     design doc + implementation plan
├── requirements.txt
├── opencode.json        (ของ OpenCode plugin ไม่เกี่ยวกับการรันแอป)
└── README.md
```

## แก้ไข/พัฒนาต่อ

- สมการและกฎการเลือกโซนอยู่ที่ `jfet_bias/solver.py` — แก้แล้วต้องรันเทสต์ใน `jfet_bias/tests/test_solver.py`
- ข้อความ error/คำเตือนอยู่ที่ `validation.py` (`MESSAGES`) และ `regions.py`
- หน้าตา/เลย์เอาต์อยู่ที่ `templates/index.html` + `static/style.css`; กราฟอยู่ที่ `static/app.js`
- เพิ่มโหมดใหม่: เพิ่มใน `solver.py` (`MODES`, สมการ), `validation.py` (`FIELDS`), และเพิ่ม `templates/_circuit_<mode>.html`

## แก้ปัญหาที่พบบ่อย

| อาการ | วิธีแก้ |
|-------|---------|
| `'python' is not recognized` | ติดตั้ง Python จาก python.org แล้วติ๊ก "Add python.exe to PATH" |
| `ModuleNotFoundError: No module named 'flask'` | ยังไม่ติดตั้ง หรือยังไม่ activate venv → `python -m pip install -r requirements.txt` |
| เปิด http://127.0.0.1:5000 ไม่ได้ | ยังไม่รันแอป หรือพอร์ตชน — ดูข้อความใน terminal |
| กราฟไม่ขึ้น แต่ตัวเลขขึ้น | ไฟล์ `jfet_bias/static/chart.umd.min.js` หาย → `git checkout -- jfet_bias/static/chart.umd.min.js` |
| หน้าเว็บขึ้นสีเข้มกว่าที่ออกแบบ | เบราว์เซอร์เปิดโหมด dark/auto-dark อยู่ — ปิดแล้วหน้าจะเป็นโทนสว่าง |

## AI assistance

โค้ด สมการ และเอกสารชุดนี้สร้างโดย AI agent (DeepSeek V4.1 Flash ใน OpenCode)
ผู้ใช้ต้องตรวจสอบสมการกับสไลด์/ตำราของวิชา และรันเทสต์ + ทดลองในเบราว์เซอร์เองก่อนส่งงาน
