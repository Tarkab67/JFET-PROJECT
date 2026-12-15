# Validation — JFET Bias Calculator

ทุกตัวเลขคำนวณมือจากสมการใน `docs/superpowers/specs/2026-12-15-jfet-bias-calculator-design.md`
แล้วเทียบกับผลที่แอปแสดง (S = saturation/Shockley, T = triode/ohmic)

## 1. Self-bias — ค่าเริ่มต้น

อินพุต: VDD 15 V, RD 1.5 kΩ, RS 1 kΩ, RG 1 MΩ, IDSS 5 mA, VP −2 V

มือ:
```
VGS = −ID·RS
ID = 5(1 + ID/2)²  (mA, kΩ)
1.25·ID² − 6·ID + 5 = 0 → ID = 1.0734 mA (รากที่ ≤ IDSS)
VGS = −1.0734 V
VDS = 15 − 1.0734(1.5 + 1) = 12.3166 V
VDS(sat) = VGS − VP = 0.9266 V  →  VDS > VDS(sat) = โซนอิ่มตัว
gm = 2√(IDSS·ID)/|VP| = 2.3166 mA/V
P_D = 1.0734 × 12.3166 = 13.22 mW
```

แอป: ID 1.07 mA, VGS −1.07 V, VDS 12.3 V, VDS(sat) 927 mV, gm 2.32 mA/V, P_D 13.2 mW — **PASS**
(modul S, ไม่มีแบนเนอร์)

## 2. Voltage divider — ค่าเริ่มต้น

อินพุต: VDD 15 V, R1 200 kΩ, R2 18 kΩ, RD 1.5 kΩ, RS 1 kΩ, IDSS 5 mA, VP −2 V

มือ:
```
VG = 15·18/218 = 1.2385 V
VGS = 1.2385 − ID
ID = 5(1 + (1.2385 − ID)/2)² → ID = 1.98 mA
VGS = −0.7414 V, VDS = 15 − 1.98·2.5 = 10.0501 V
VDS(sat) = 1.2586 V → โซนอิ่มตัว
```

แอป: VG 1.24 V, ID 1.98 mA, VGS −0.74 V, VDS 10.1 V — **PASS**

## 3. Fixed bias — ค่าเริ่มต้น

อินพุต: VDD 15 V, VGG 1 V, RD 1.5 kΩ, IDSS 5 mA, VP −2 V

มือ:
```
VGS = −VGG = −1 V
ID = 5(1 − 1/2)² = 1.25 mA
VDS = 15 − 1.25·1.5 = 13.125 V, VDS(sat) = 1 V → โซนอิ่มตัว
```

แอป: ID 1.25 mA, VGS −1 V, VDS 13.1 V — **PASS**

## 4. Fixed bias — โซน ohmic (triode)

อินพุต: VDD 15 V, VGG 1 V, RD 20 kΩ, IDSS 5 mA, VP −2 V
(ค่าเริ่มต้นที่ VGS = −1 ให้ ID 1.25 mA แต่ RD 20 kΩ รับกระแสนั้นไม่ได้ → จุด Q ตกลงโซน ohmic)

มือ (k = IDSS/VP² = 1.25 mA/V²):
```
ID = k[2(VGS − VP)VDS − VDS²], VGS = −1, VDS = 15 − 20·ID
แก้ได้ ID = 0.732181 mA, VDS = 0.356374 V
VDS(sat) = 1 V → VDS < VDS(sat) = โซน ohmic
gm = 2·k·VDS = 0.891 mA/V
P_D = 0.732181 × 0.356374 = 0.261 mW
```

แอป: ID 732 µA, VDS 356 mV, gm 0.891 mA/V, P_D 261 µW + แบนเนอร์ "โซน ohmic" — **PASS**

## 5. Fixed bias — cutoff

อินพุต: VDD 15 V, VGG 2 V, RD 1.5 kΩ, IDSS 5 mA, VP −2 V

มือ: VGS = −2 V = VP → ID = 0, VDS = VDD = 15 V

แอป: ID 0, VDS 15 V, แบนเนอร์ cutoff — **PASS**

## 6. Error — VGS > 0 (เกตนํา)

อินพุต: divider VDD 15 V, R1 10 kΩ, R2 90 kΩ, RD 1.5 kΩ, RS 1 kΩ, IDSS 5 mA, VP −2 V

มือ: VG = 13.5 V; รากของสมการให้ VGS > 0 → โมเดล Shockley ใช้ไม่ได้

แอป: แบนเนอร์ ERROR ระบุ VGS > 0 และเกต-แชนเนลเป็นไดโอด, ไม่มีตารางผลลัพธ์/กราฟ — **PASS**

## 7. Error — อินพุตผิดกติกา

| อินพุต | ผลที่เห็น |
|--------|-----------|
| RD = 0 | "RD ต้องมากกว่า 0 Ω (R = 0 ไม่ใช่วงจร bias)" ไม่มีผลลัพธ์ |
| VP = 2 | "VP = VGS(off) ของ n-channel JFET ต้องติดลบ (เช่น −2 V)" |
| IDSS = 0 | "IDSS คือกระแสอิ่มตัวที่ VGS = 0 ต้องมากกว่า 0" |
| RS = "1k" | "กรุณากรอกตัวเลขในช่อง แล้วเลือกหน่วยจากเมนู" (ค่าที่พิมพ์ยังอยู่ในช่อง) |

## เทสต์อัตโนมัติ

```
.venv\Scripts\python -m unittest discover -s jfet_bias/tests -t . -v
Ran 37 tests ... OK
```

## การตรวจสอบของผู้ใช้ (ต้องทำเองก่อนส่ง)

1. อ่านสมการ 3 โหมดเทียบกับสไลด์/โจทย์ของวิชา
2. รันคำสั่งเทสต์ข้างบน
3. เปิดแอปและไล่ทีละโหมด: ค่าเริ่มต้น → เปลี่ยน RD เป็น 20 kΩ (ohmic) → ใส่ RD = 0 (error)
4. จด screenshot/ค่าที่เห็นลงรายงาน
