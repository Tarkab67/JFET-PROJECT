"""Reproduce the Lab 06 cases EE01-EE09 and model-limit checks.

The expected values come from the textbook equations written out explicitly in
this file (not from ``jfet_bias.solver``), so a bug shared with the app cannot
hide here. ``Observed`` is parsed out of the HTML the Flask app actually
returns, exactly as it appears in the browser table.

Usage (from the repo root):

    .venv\\Scripts\\python tools\\check_assignment_cases.py
    .venv\\Scripts\\python tools\\check_assignment_cases.py --json _tmp/cases.json

Exit code 0 = every case PASS, 1 = at least one FAIL.
"""

from __future__ import annotations

import json
import re
import sys
from math import sqrt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from jfet_bias.app import create_app


def form(device: str, mode: str, **values: tuple[float, str]) -> dict[str, str]:
    data = {"device": device, "mode": mode}
    for key, (value, unit) in values.items():
        data[key] = str(value)
        data[f"{key}_unit"] = unit
    return data


def parse(html: str) -> dict:
    rows = {}
    for symbol, value in re.findall(r"<tr><th>(.*?)</th><td>(.*?)</td>", html, re.S):
        rows[re.sub(r"\s+", " ", symbol).strip()] = value.strip()
    banners = [
        {"level": level, "text": re.sub(r"<[^>]+>", " ", text).strip()}
        for level, text in re.findall(r'<div class="banner (\w+)">(.*?)</div>', html, re.S)
    ]
    errors = [
        re.sub(r"<[^>]+>", " ", text).strip()
        for text in re.findall(r'<p class="field-error">(.*?)</p>', html, re.S)
    ]
    tag = re.search(r'<span class="tag">(.*?)</span>', html, re.S)
    return {
        "rows": rows,
        "banners": banners,
        "field_errors": errors,
        "region": re.sub(r"\s+", " ", tag.group(1)).strip() if tag else None,
        "has_results": '<table class="results">' in html,
        "has_charts": "transferChart" in html,
    }


UNITS = {
    "V": 1.0, "mV": 1e-3, "µV": 1e-6,
    "A": 1.0, "mA": 1e-3, "µA": 1e-6,
    "MΩ": 1e6, "kΩ": 1e3, "Ω": 1.0,
    "W": 1.0, "mW": 1e-3, "µW": 1e-6,
    "A/V": 1.0, "mA/V": 1e-3, "µA/V": 1e-6,
    "mA/V²": 1e-3, "µA/V²": 1e-6, "A/V²": 1.0,
}


def si(text: str | None) -> float | None:
    if not text:
        return None
    match = re.fullmatch(r"([-+]?[\d.]+)\s*(\S+)", text)
    if not match:
        return None
    factor = UNITS.get(match.group(2))
    return None if factor is None else float(match.group(1)) * factor


def lookup(rows: dict[str, str], symbol: str) -> str | None:
    """Rows are keyed by the whole left-hand side, e.g. 'VDS(sat) = VGS − VP'."""
    if symbol == "PD":
        symbol = "P_D"
    for key, value in rows.items():
        if key == symbol or (symbol == "VDS(sat)" and key.startswith("VDS(sat)")):
            return value
    return None


def compare(rows: dict[str, str], expected: dict[str, float]) -> list[dict]:
    checks = []
    for symbol, wanted in expected.items():
        shown = lookup(rows, symbol)
        got = si(shown)
        tolerance = max(abs(wanted) * 0.006, 1e-15)  # UI rounds to 3 sig figs
        ok = got is not None and abs(got - wanted) <= tolerance
        checks.append({"qty": symbol, "observed": shown,
                       "expected": f"{wanted:.6g}", "pass": ok})
    return checks


def region_check(observed: dict, wanted: str) -> dict:
    shown = observed["region"] or ""
    return {"qty": "region", "observed": shown, "expected": wanted,
            "pass": wanted in shown}


# --------------------------------------------------------------- equations
# Generic checks shared by every operating-point case.

def shockley(idss: float, vp: float, vgs: float) -> float:
    if vgs <= vp:
        return 0.0
    return idss * (1.0 - vgs / vp) ** 2


def square_law(k: float, vt: float, vgs: float) -> float:
    if vgs <= vt:
        return 0.0
    return k * (vgs - vt) ** 2


def shockley_gm(idss: float, vp: float, ident: float) -> float:
    return 2.0 * sqrt(idss * ident) / abs(vp)


def square_gm(k: float, ident: float) -> float:
    return 2.0 * sqrt(k * ident)


def physical_root(roots: list[float], vgs_of, vds_of, threshold: float) -> float:
    """Keep the root with ID >= 0, VGS > threshold and VDS >= VGS - threshold."""
    for current in sorted(r for r in roots if r >= -1e-12):
        current = max(current, 0.0)
        vgs = vgs_of(current)
        vds = vds_of(current)
        if vgs > threshold + 1e-12 and vds >= vgs - threshold - 1e-9 and vds >= -1e-9:
            return current
    raise AssertionError("no physical root")


def quadratic(a: float, b: float, c: float) -> list[float]:
    if abs(a) < 1e-18:
        return [-c / b]
    disc = b * b - 4.0 * a * c
    return [(-b - sqrt(disc)) / (2.0 * a), (-b + sqrt(disc)) / (2.0 * a)]


def jfet_quadratic(idss: float, vp: float, rs: float, vg: float) -> list[float]:
    """Shockley + VGS = VG - ID*RS, written in ID."""
    u = 1.0 - vg / vp
    m = rs / vp
    return quadratic(idss * m * m, 2.0 * idss * u * m - 1.0, idss * u * u)


def emosfet_quadratic(k: float, vt: float, rs: float, vg: float) -> list[float]:
    """Square-law + VGS = VG - ID*RS, written in ID."""
    u = vg - vt
    return quadratic(k * rs * rs, -2.0 * k * u * rs - 1.0, k * u * u)


# --------------------------------------------------------------- EE cases
IDSS, VP = 8e-3, -4.0            # same device as Lab 5 (k = 0.5 mA/V^2)


def case_ee01() -> dict:
    """JFET fixed bias (Lab 5 J3 values): VGS = -VGG."""
    vdd, rd, vgg = 15.0, 2e3, 2.0
    vgs = -vgg
    ident = shockley(IDSS, VP, vgs)
    return {
        "device": "jfet", "mode": "fixed",
        "inputs": "VDD 15 V, VGG 2 V, RD 2 kΩ, RG 1 MΩ, IDSS 8 mA, VP −4 V",
        "form": form("jfet", "fixed", vdd=(15, "V"), vgg=(2, "V"), rd=(2, "kohm"),
                     rg=(1, "Mohm"), idss=(8, "mA"), vp=(-4, "V")),
        "expected": {"ID": ident, "VGS": vgs, "VDS": vdd - ident * rd,
                     "VG": vgs, "VD": vdd - ident * rd, "VS": 0.0,
                     "VDS(sat)": vgs - VP, "gm": shockley_gm(IDSS, VP, ident)},
        "region": "saturation",
    }


def case_ee02() -> dict:
    """JFET self-bias: Shockley meets VGS = -ID*RS."""
    vdd, rd, rs = 15.0, 2e3, 1e3
    vgs_of = lambda current: -current * rs
    ident = physical_root(jfet_quadratic(IDSS, VP, rs, 0.0), vgs_of,
                          lambda current: vdd - current * (rd + rs), VP)
    vgs = vgs_of(ident)
    return {
        "device": "jfet", "mode": "self",
        "inputs": "VDD 15 V, RD 2 kΩ, RS 1 kΩ, RG 1 MΩ, IDSS 8 mA, VP −4 V",
        "form": form("jfet", "self", vdd=(15, "V"), rd=(2, "kohm"), rs=(1, "kohm"),
                     rg=(1, "Mohm"), idss=(8, "mA"), vp=(-4, "V")),
        "expected": {"ID": ident, "VGS": vgs, "VDS": vdd - ident * (rd + rs),
                     "VG": 0.0, "VD": vdd - ident * rd, "VS": ident * rs,
                     "VDS(sat)": vgs - VP, "gm": shockley_gm(IDSS, VP, ident)},
        "region": "saturation",
    }


def case_ee03() -> dict:
    """JFET voltage-divider bias: VG from R1/R2, VGS = VG - ID*RS."""
    vdd, rd, rs, r1, r2 = 15.0, 1e3, 1e3, 400e3, 100e3
    vg = vdd * r2 / (r1 + r2)
    vgs_of = lambda current: vg - current * rs
    ident = physical_root(jfet_quadratic(IDSS, VP, rs, vg), vgs_of,
                          lambda current: vdd - current * (rd + rs), VP)
    vgs = vgs_of(ident)
    return {
        "device": "jfet", "mode": "divider",
        "inputs": "VDD 15 V, RD 1 kΩ, RS 1 kΩ, R1 400 kΩ, R2 100 kΩ, IDSS 8 mA, VP −4 V",
        "form": form("jfet", "divider", vdd=(15, "V"), rd=(1, "kohm"), rs=(1, "kohm"),
                     r1=(400, "kohm"), r2=(100, "kohm"), idss=(8, "mA"), vp=(-4, "V")),
        "expected": {"ID": ident, "VGS": vgs, "VDS": vdd - ident * (rd + rs),
                     "VG": vg, "VD": vdd - ident * rd, "VS": ident * rs,
                     "VDS(sat)": vgs - VP, "gm": shockley_gm(IDSS, VP, ident)},
        "region": "saturation",
    }


def case_ee04() -> dict:
    """d-MOSFET fixed bias with VGS = +1 V (enhancement side)."""
    vdd, rd, vg = 15.0, 500.0, 1.0
    ident = shockley(IDSS, VP, vg)
    return {
        "device": "dmosfet", "mode": "fixed",
        "inputs": "VDD 15 V, RD 0.5 kΩ, RS 0, IDSS 8 mA, VP −4 V, VG +1 V",
        "form": form("dmosfet", "fixed", vdd=(15, "V"), rd=(0.5, "kohm"),
                     rg=(1, "Mohm"), idss=(8, "mA"), vp=(-4, "V"), vg=(1, "V")),
        "expected": {"ID": ident, "VGS": vg, "VDS": vdd - ident * rd,
                     "VG": vg, "VD": vdd - ident * rd, "VS": 0.0,
                     "VDS(sat)": vg - VP, "gm": shockley_gm(IDSS, VP, ident)},
        "region": "saturation",
    }


def case_ee05() -> dict:
    """d-MOSFET self-bias uses the same Shockley + RS loop as JFET self-bias."""
    vdd, rd, rs = 15.0, 2e3, 1e3
    vgs_of = lambda current: -current * rs
    ident = physical_root(jfet_quadratic(IDSS, VP, rs, 0.0), vgs_of,
                          lambda current: vdd - current * (rd + rs), VP)
    vgs = vgs_of(ident)
    return {
        "device": "dmosfet", "mode": "self",
        "inputs": "VDD 15 V, RD 2 kΩ, RS 1 kΩ, RG 1 MΩ, IDSS 8 mA, VP −4 V",
        "form": form("dmosfet", "self", vdd=(15, "V"), rd=(2, "kohm"), rs=(1, "kohm"),
                     rg=(1, "Mohm"), idss=(8, "mA"), vp=(-4, "V")),
        "expected": {"ID": ident, "VGS": vgs, "VDS": vdd - ident * (rd + rs),
                     "VG": 0.0, "VD": vdd - ident * rd, "VS": ident * rs,
                     "VDS(sat)": vgs - VP, "gm": shockley_gm(IDSS, VP, ident)},
        "region": "saturation",
    }


def case_ee06() -> dict:
    """d-MOSFET voltage-divider bias lands on the positive VGS side."""
    vdd, rd, rs, r1, r2 = 15.0, 500.0, 200.0, 400e3, 100e3
    vg = vdd * r2 / (r1 + r2)
    vgs_of = lambda current: vg - current * rs
    ident = physical_root(jfet_quadratic(IDSS, VP, rs, vg), vgs_of,
                          lambda current: vdd - current * (rd + rs), VP)
    vgs = vgs_of(ident)
    return {
        "device": "dmosfet", "mode": "divider",
        "inputs": "VDD 15 V, RD 0.5 kΩ, RS 0.2 kΩ, R1 400 kΩ, R2 100 kΩ, IDSS 8 mA, VP −4 V",
        "form": form("dmosfet", "divider", vdd=(15, "V"), rd=(0.5, "kohm"),
                     rs=(0.2, "kohm"), r1=(400, "kohm"), r2=(100, "kohm"),
                     idss=(8, "mA"), vp=(-4, "V")),
        "expected": {"ID": ident, "VGS": vgs, "VDS": vdd - ident * (rd + rs),
                     "VG": vg, "VD": vdd - ident * rd, "VS": ident * rs,
                     "VDS(sat)": vgs - VP, "gm": shockley_gm(IDSS, VP, ident)},
        "region": "saturation",
    }


def case_ee07() -> dict:
    """e-MOSFET fixed bias: ID = K(VGS - VT)^2 with VGS = VG."""
    vdd, rd, vg, vt, k = 15.0, 2e3, 4.0, 2.0, 1e-3
    ident = square_law(k, vt, vg)
    return {
        "device": "emosfet", "mode": "fixed",
        "inputs": "VDD 15 V, RD 2 kΩ, RS 0, VT 2 V, K 1 mA/V², VG +4 V",
        "form": form("emosfet", "fixed", vdd=(15, "V"), rd=(2, "kohm"),
                     rg=(1, "Mohm"), vt=(2, "V"), k=(1, "mAV2"), vg=(4, "V")),
        "expected": {"ID": ident, "VGS": vg, "VDS": vdd - ident * rd,
                     "VG": vg, "VD": vdd - ident * rd, "VS": 0.0,
                     "VDS(sat)": vg - vt, "gm": square_gm(k, ident)},
        "region": "saturation",
    }


def case_ee08() -> dict:
    """e-MOSFET divider: VGS = VG - ID*RS with VG from R1/R2."""
    vdd, rd, rs, r1, r2, vt, k = 15.0, 2e3, 500.0, 200e3, 100e3, 2.0, 0.5e-3
    vg = vdd * r2 / (r1 + r2)
    vgs_of = lambda current: vg - current * rs
    ident = physical_root(emosfet_quadratic(k, vt, rs, vg), vgs_of,
                          lambda current: vdd - current * (rd + rs), vt)
    vgs = vgs_of(ident)
    return {
        "device": "emosfet", "mode": "divider",
        "inputs": "VDD 15 V, RD 2 kΩ, RS 0.5 kΩ, R1 200 kΩ, R2 100 kΩ, VT 2 V, K 0.5 mA/V²",
        "form": form("emosfet", "divider", vdd=(15, "V"), rd=(2, "kohm"),
                     rs=(0.5, "kohm"), r1=(200, "kohm"), r2=(100, "kohm"),
                     vt=(2, "V"), k=(0.5, "mAV2")),
        "expected": {"ID": ident, "VGS": vgs, "VDS": vdd - ident * (rd + rs),
                     "VG": vg, "VD": vdd - ident * rd, "VS": ident * rs,
                     "VDS(sat)": vgs - vt, "gm": square_gm(k, ident)},
        "region": "saturation",
    }


def case_ee09() -> dict:
    """e-MOSFET drain-feedback: VGS = VD = VDD - ID*RD, source grounded."""
    vdd, rd, vt, k = 12.0, 2e3, 2.0, 1e-3
    vgs_of = lambda current: vdd - current * rd
    ident = physical_root(emosfet_quadratic(k, vt, rd, vdd), vgs_of,
                          lambda current: vdd - current * rd, vt)
    vgs = vgs_of(ident)
    return {
        "device": "emosfet", "mode": "feedback",
        "inputs": "VDD 12 V, RD 2 kΩ, RS 0, RG 1 MΩ (gate to drain), VT 2 V, K 1 mA/V²",
        "form": form("emosfet", "feedback", vdd=(12, "V"), rd=(2, "kohm"),
                     rg=(1, "Mohm"), vt=(2, "V"), k=(1, "mAV2")),
        "expected": {"ID": ident, "VGS": vgs, "VDS": vgs,
                     "VG": vgs, "VD": vgs, "VS": 0.0,
                     "VDS(sat)": vgs - vt, "gm": square_gm(k, ident)},
        "region": "saturation",
    }


CASES = {
    "EE01": case_ee01, "EE02": case_ee02, "EE03": case_ee03, "EE04": case_ee04,
    "EE05": case_ee05, "EE06": case_ee06, "EE07": case_ee07, "EE08": case_ee08,
    "EE09": case_ee09,
}


def model_limit_cases(client) -> dict:
    """Boundary behaviour: threshold cutoff, gate diode limit, ohmic fallback."""
    report = {}

    # M1: EE07 with VG lowered below VT -> cutoff, never negative current.
    cutoff_form = form("emosfet", "fixed", vdd=(15, "V"), rd=(2, "kohm"),
                       rg=(1, "Mohm"), vt=(2, "V"), k=(1, "mAV2"), vg=(1, "V"))
    cutoff = parse(client.post("/calculate", data=cutoff_form).get_data(as_text=True))
    checks = compare(cutoff["rows"], {"ID": 0.0, "VGS": 1.0, "VDS": 15.0,
                                      "VG": 1.0, "VD": 15.0, "VS": 0.0})
    checks.append(region_check(cutoff, "cutoff"))
    checks.append({
        "qty": "cutoff theory banner",
        "observed": next((b["text"] for b in cutoff["banners"] if b["level"] == "warning"), "-"),
        "expected": "VT + cut-off reason",
        "pass": any("VT" in b["text"] and "Cutoff" in b["text"] for b in cutoff["banners"]),
    })
    checks.append({"qty": "no fabricated numbers", "observed": str(cutoff["has_results"]),
                   "expected": "True (0 mA is the answer)", "pass": cutoff["has_results"]})
    report["M1"] = {
        "inputs": "EE07 with VG = 1 V < VT = 2 V",
        "observed_rows": cutoff["rows"],
        "banners": [b["text"] for b in cutoff["banners"]],
        "region": cutoff["region"],
        "checks": checks,
        "pass": all(c["pass"] for c in checks),
    }

    # M2: JFET divider biased into forward gate -> fatal gate_forward, no numbers.
    fatal_form = form("jfet", "divider", vdd=(15, "V"), r1=(10, "kohm"),
                      r2=(90, "kohm"), rd=(1.5, "kohm"), rs=(1, "kohm"),
                      idss=(5, "mA"), vp=(-2, "V"))
    fatal = parse(client.post("/calculate", data=fatal_form).get_data(as_text=True))
    fatal_text = " ".join(b["text"] for b in fatal["banners"])
    fatal_checks = [
        {"qty": "JFET VGS > 0: theory banner",
         "observed": (fatal["banners"] or [{"text": "-"}])[0]["text"],
         "expected": "VGS + pn diode reason",
         "pass": "VGS" in fatal_text and "ไดโอด" in fatal_text},
        {"qty": "JFET VGS > 0: no numbers", "observed": str(fatal["has_results"]),
         "expected": "False", "pass": not fatal["has_results"]},
        {"qty": "JFET VGS > 0: no charts", "observed": str(fatal["has_charts"]),
         "expected": "False", "pass": not fatal["has_charts"]},
    ]
    report["M2"] = {
        "inputs": "JFET divider VDD 15 V, R1 10 kΩ, R2 90 kΩ, IDSS 5 mA, VP −2 V (VG = 13.5 V)",
        "banners": [b["text"] for b in fatal["banners"]],
        "field_errors": fatal["field_errors"],
        "checks": fatal_checks,
        "pass": all(c["pass"] for c in fatal_checks),
    }

    # M3: EE02 with VDD lowered to 6 V -> Shockley fails VDS >= VDS(sat);
    # the triode (ohmic) model must be used and flagged with a warning.
    vdd, rd, rs, kt = 6.0, 2e3, 1e3, IDSS / VP ** 2
    a_val = 0.0 - VP
    total = rd + rs
    triode_id = next(
        current for current in sorted(quadratic(
            kt * (2.0 * rs * total - total ** 2),
            kt * (-2.0 * a_val * total - 2.0 * rs * vdd + 2.0 * vdd * total) - 1.0,
            kt * (2.0 * a_val * vdd - vdd ** 2)))
        if current > 0 and 0 <= vdd - current * total <= (vdd - current * rs) - VP
    )
    triode_vds = vdd - triode_id * total
    triode_vgs = -triode_id * rs
    ohmic_form = form("jfet", "self", vdd=(6, "V"), rd=(2, "kohm"), rs=(1, "kohm"),
                      rg=(1, "Mohm"), idss=(8, "mA"), vp=(-4, "V"))
    ohmic = parse(client.post("/calculate", data=ohmic_form).get_data(as_text=True))
    ohmic_checks = compare(ohmic["rows"], {
        "ID": triode_id, "VGS": triode_vgs, "VDS": triode_vds,
        "VDS(sat)": triode_vgs - VP, "gm": 2.0 * kt * triode_vds,
    })
    ohmic_checks.append(region_check(ohmic, "ohmic"))
    ohmic_checks.append({
        "qty": "ohmic warning banner",
        "observed": next((b["text"] for b in ohmic["banners"] if b["level"] == "warning"), "-"),
        "expected": "VDS < VDS(sat) + triode model",
        "pass": any("โซน ohmic" in b["text"] and "VDS(sat)" in b["text"]
                    for b in ohmic["banners"]),
    })
    report["M3"] = {
        "inputs": "EE02 with VDD = 6 V (Shockley root fails VDS >= VDS(sat))",
        "observed_rows": ohmic["rows"],
        "banners": [b["text"] for b in ohmic["banners"]],
        "region": ohmic["region"],
        "checks": ohmic_checks,
        "pass": all(c["pass"] for c in ohmic_checks) and ohmic["has_results"],
    }
    return report


MODEL_LIMITS = ("M1", "M2", "M3")


def run() -> dict:
    client = create_app().test_client()
    report = {}

    for name, build in CASES.items():
        case = build()
        observed = parse(client.post("/calculate", data=case["form"]).get_data(as_text=True))
        checks = compare(observed["rows"], case["expected"])
        checks.append(region_check(observed, case["region"]))
        checks.append({
            "qty": "no field errors",
            "observed": "; ".join(observed["field_errors"]) or "-",
            "expected": "none",
            "pass": not observed["field_errors"],
        })
        report[name] = {
            "device": case["device"],
            "mode": case["mode"],
            "inputs": case["inputs"],
            "expected": case["expected"],
            "observed_rows": observed["rows"],
            "banners": [b["text"] for b in observed["banners"]],
            "field_errors": observed["field_errors"],
            "region": observed["region"],
            "checks": checks,
            "pass": (all(c["pass"] for c in checks)
                     and observed["has_results"] and observed["has_charts"]),
        }

    report.update(model_limit_cases(client))
    return report


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    report = run()
    names = list(CASES) + list(MODEL_LIMITS)
    failed = 0
    for name in names:
        case = report[name]
        print(f"{name}: {'PASS' if case['pass'] else 'FAIL'}")
        for check in case["checks"]:
            flag = "ok  " if check["pass"] else "FAIL"
            print(f"  {flag} {check['qty']:<28} observed={check['observed']!r:<32} "
                  f"expected={check['expected']}")
        failed += 0 if case["pass"] else 1

    if "--json" in sys.argv:
        target = sys.argv[sys.argv.index("--json") + 1]
        path = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
        print(f"\nwrote {target}")

    print(f"\n{len(names) - failed}/{len(names)} cases PASS")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
