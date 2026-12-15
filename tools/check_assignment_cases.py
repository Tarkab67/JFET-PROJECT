"""Reproduce the assignment cases J1-J6 and compare them with hand calculations.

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


def form(mode: str, **values: tuple[float, str]) -> dict[str, str]:
    data = {"mode": mode}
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
        if key.startswith(symbol):
            return value
    return None


def compare(rows: dict[str, str], expected: dict[str, float]) -> list[dict]:
    checks = []
    for symbol, wanted in expected.items():
        shown = lookup(rows, symbol)
        got = si(shown)
        # The UI rounds to 3 significant figures, so 0.6 % covers the display.
        ok = got is not None and abs(got - wanted) <= max(abs(wanted) * 0.006, 1e-15)
        checks.append({"qty": symbol, "observed": shown,
                       "expected": f"{wanted:.6g}", "pass": ok})
    return checks


def region_check(observed: dict, wanted: str) -> dict:
    shown = observed["region"] or ""
    return {"qty": "region", "observed": shown, "expected": wanted,
            "pass": wanted in shown}


# --------------------------------------------------------------- device + cases
IDSS, VP = 8e-3, -4.0            # J1-J5 use one device: IDSS 8 mA, VP -4 V
K = IDSS / VP ** 2               # 0.5 mA/V^2


def saturation_gm(ident: float) -> float:
    """gm = 2*sqrt(IDSS*ID)/|VP| (saturation, Shockley)."""
    return 2.0 * sqrt(IDSS * ident) / abs(VP)


def case_j1() -> dict:
    """VGS = 0 V => transfer curve peaks at ID = IDSS."""
    ident = IDSS * (1.0 - 0.0 / VP) ** 2
    return {
        "inputs": "VDD 15 V, VGG 0 V, RD 1 kΩ, RG 1 MΩ, IDSS 8 mA, VP -4 V",
        "form": form("fixed", vdd=(15, "V"), vgg=(0, "V"), rd=(1, "kohm"),
                     rg=(1, "Mohm"), idss=(8, "mA"), vp=(-4, "V")),
        "expected": {"ID": ident, "VGS": 0.0, "VDS": 15.0 - ident * 1e3,
                     "VDS(sat)": -VP, "gm": saturation_gm(ident)},
        "region": "saturation",
    }


def case_j2() -> dict:
    """VGS = VP => cutoff, ID = 0, VDS = VDD."""
    return {
        "inputs": "VDD 15 V, VGG 4 V (= |VP|), RD 2 kΩ, RG 1 MΩ, IDSS 8 mA, VP -4 V",
        "form": form("fixed", vdd=(15, "V"), vgg=(4, "V"), rd=(2, "kohm"),
                     rg=(1, "Mohm"), idss=(8, "mA"), vp=(-4, "V")),
        "expected": {"ID": 0.0, "VGS": VP, "VDS": 15.0, "VDS(sat)": 0.0},
        "region": "cutoff",
    }


def case_j3() -> dict:
    """VGS = -2 V (half of VP) => ID = IDSS/4."""
    ident = IDSS * (1.0 - (-2.0) / VP) ** 2
    return {
        "inputs": "VDD 15 V, VGG 2 V, RD 2 kΩ, RG 1 MΩ, IDSS 8 mA, VP -4 V",
        "form": form("fixed", vdd=(15, "V"), vgg=(2, "V"), rd=(2, "kohm"),
                     rg=(1, "Mohm"), idss=(8, "mA"), vp=(-4, "V")),
        "expected": {"ID": ident, "VGS": -2.0, "VDS": 15.0 - ident * 2e3,
                     "VDS(sat)": -2.0 - VP, "gm": saturation_gm(ident)},
        "region": "saturation",
    }


def case_j4() -> dict:
    """Self-bias, VDD 15 V: ID^2 - 10 ID + 16 = 0 (mA) => roots 2 and 8 mA."""
    ident = 2e-3                      # 8 mA is rejected, see docs/validation.md
    vgs = -ident * 1e3                # VGS = -ID*RS, RS = 1 kΩ
    return {
        "inputs": "VDD 15 V, RD 2 kΩ, RS 1 kΩ, RG 1 MΩ, IDSS 8 mA, VP -4 V",
        "form": form("self", vdd=(15, "V"), rd=(2, "kohm"), rs=(1, "kohm"),
                     rg=(1, "Mohm"), idss=(8, "mA"), vp=(-4, "V")),
        "expected": {"ID": ident, "VGS": vgs, "VDS": 15.0 - ident * 3e3,
                     "VDS(sat)": vgs - VP, "gm": saturation_gm(ident),
                     "PD": ident * (15.0 - ident * 3e3)},
        "region": "saturation",
    }


def case_j5() -> dict:
    """Same circuit, VDD 6 V: Shockley gives VDS = 0 V, so solve the triode model."""
    ident = (-1.0 + sqrt(1.0 + 4 * 1.5 * 6.0)) / (2 * 1.5) * 1e-3   # 1.5 ID^2 + ID - 6 = 0
    vds = 6.0 - ident * 3e3
    vgs = -ident * 1e3
    return {
        "inputs": "VDD 6 V (rest as J4)",
        "form": form("self", vdd=(6, "V"), rd=(2, "kohm"), rs=(1, "kohm"),
                     rg=(1, "Mohm"), idss=(8, "mA"), vp=(-4, "V")),
        "expected": {"ID": ident, "VGS": vgs, "VDS": vds,
                     "VDS(sat)": vgs - VP, "gm": 2 * K * vds, "PD": ident * vds},
        "region": "ohmic",
    }


CASES = {"J1": case_j1, "J2": case_j2, "J3": case_j3, "J4": case_j4, "J5": case_j5}


def run() -> dict:
    client = create_app().test_client()
    report = {}

    for name, build in CASES.items():
        case = build()
        observed = parse(client.post("/calculate", data=case["form"]).get_data(as_text=True))
        checks = compare(observed["rows"], case["expected"])
        checks.append(region_check(observed, case["region"]))
        report[name] = {
            "inputs": case["inputs"],
            "expected": case["expected"],
            "observed_rows": observed["rows"],
            "banners": [b["text"] for b in observed["banners"]],
            "field_errors": observed["field_errors"],
            "region": observed["region"],
            "checks": checks,
            "pass": all(c["pass"] for c in checks) and observed["has_results"],
        }

    # J6: input validation (VP > 0) and model limit (VGS > 0) must block numbers.
    vp_positive = parse(client.post("/calculate", data=form(
        "self", vdd=(15, "V"), rd=(2, "kohm"), rs=(1, "kohm"), rg=(1, "Mohm"),
        idss=(8, "mA"), vp=(2, "V"),
    )).get_data(as_text=True))
    gate_forward = parse(client.post("/calculate", data=form(
        "divider", vdd=(15, "V"), r1=(10, "kohm"), r2=(90, "kohm"),
        rd=(1.5, "kohm"), rs=(1, "kohm"), idss=(5, "mA"), vp=(-2, "V"),
    )).get_data(as_text=True))

    j6_checks = [
        {"qty": "VP > 0: field error", "observed": (vp_positive["field_errors"] or ["-"])[0],
         "expected": "ข้อความใต้ช่อง VP", "pass": bool(vp_positive["field_errors"])},
        {"qty": "VP > 0: no numbers", "observed": str(vp_positive["has_results"]),
         "expected": "False", "pass": not vp_positive["has_results"]},
        {"qty": "VP > 0: no charts", "observed": str(vp_positive["has_charts"]),
         "expected": "False", "pass": not vp_positive["has_charts"]},
        {"qty": "VGS > 0: theory banner",
         "observed": (gate_forward["banners"] or [{"text": "-"}])[0]["text"],
         "expected": "VGS > 0 + ไดโอด", "pass": any("VGS" in b["text"] for b in gate_forward["banners"])},
        {"qty": "VGS > 0: no numbers", "observed": str(gate_forward["has_results"]),
         "expected": "False", "pass": not gate_forward["has_results"]},
    ]
    report["J6"] = {
        "inputs": "VP = +2 V (J6a) / divider R1 10 kΩ, R2 90 kΩ (J6b)",
        "checks": j6_checks,
        "pass": all(c["pass"] for c in j6_checks),
    }
    return report


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    report = run()
    failed = 0
    for name in ("J1", "J2", "J3", "J4", "J5", "J6"):
        case = report[name]
        print(f"{name}: {'PASS' if case['pass'] else 'FAIL'}")
        for check in case["checks"]:
            flag = "ok  " if check["pass"] else "FAIL"
            print(f"  {flag} {check['qty']:<22} observed={check['observed']!r:<28} "
                  f"expected={check['expected']}")
        failed += 0 if case["pass"] else 1

    if "--json" in sys.argv:
        target = sys.argv[sys.argv.index("--json") + 1]
        with open(target, "w", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
        print(f"\nwrote {target}")

    print(f"\n{6 - failed}/6 cases PASS")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
