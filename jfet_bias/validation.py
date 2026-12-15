"""Input parsing, unit normalisation and tier-1 input rules."""

from __future__ import annotations

from dataclasses import dataclass

from .solver import Bias, MODES

MESSAGES = {
    "number_invalid": "กรุณากรอกตัวเลขในช่อง แล้วเลือกหน่วยจากเมนู",
    "vdd_positive": "แหล่งจ่าย VDD ต้องมากกว่า 0 V",
    "rd_positive": "RD ต้องมากกว่า 0 Ω (R = 0 ไม่ใช่วงจร bias)",
    "rs_positive": "RS ต้องมากกว่า 0 Ω (R = 0 ไม่ใช่วงจร bias)",
    "rg_positive": "RG ต้องมากกว่า 0 Ω",
    "r1_positive": "R1 ต้องมากกว่า 0 Ω",
    "r2_positive": "R2 ต้องมากกว่า 0 Ω",
    "idss_positive": "IDSS คือกระแสอิ่มตัวที่ VGS = 0 ต้องมากกว่า 0",
    "vp_negative": "VP = VGS(off) ของ n-channel JFET ต้องติดลบ (เช่น −2 V)",
    "vgg_nonnegative": "VGG กรอกเป็นขนาดของแหล่งจ่ายลบ ต้อง ≥ 0",
    "mode_invalid": "โหมดวงจรไม่ถูกต้อง",
}

_UNIT_SETS = {
    "voltage": (("V", "V", 1.0),),
    "current": (("uA", "µA", 1e-6), ("mA", "mA", 1e-3), ("A", "A", 1.0)),
    "resistance": (("ohm", "Ω", 1.0), ("kohm", "kΩ", 1e3), ("Mohm", "MΩ", 1e6)),
}


@dataclass(frozen=True)
class Field:
    key: str
    symbol: str
    label: str
    kind: str
    default: float
    default_unit: str
    required_positive: bool = False


def _f(key: str, symbol: str, label: str, kind: str, default: float,
       default_unit: str, required_positive: bool = False) -> Field:
    return Field(key, symbol, label, kind, default, default_unit, required_positive)


_VDD = lambda: _f("vdd", "VDD", "แรงดันแหล่งจ่าย", "voltage", 15.0, "V", True)
_IDSS = lambda: _f("idss", "IDSS", "กระแสอิ่มตัว (VGS = 0)", "current", 5e-3, "mA", True)
_VP = lambda: _f("vp", "VP", "แรงดันตัดยอด VGS(off)", "voltage", -2.0, "V")
_RD = lambda: _f("rd", "RD", "ตัวต้านทานเดรน", "resistance", 1.5e3, "kohm", True)
_RS = lambda: _f("rs", "RS", "ตัวต้านทานซอร์ส", "resistance", 1e3, "kohm", True)
_RG = lambda: _f("rg", "RG", "ตัวต้านทานเกต", "resistance", 1e6, "Mohm", True)
_R1 = lambda: _f("r1", "R1", "ตัวต้านทาน divider ตัวบน", "resistance", 200e3, "kohm", True)
_R2 = lambda: _f("r2", "R2", "ตัวต้านทาน divider ตัวล่าง", "resistance", 18e3, "kohm", True)
_VGG = lambda: _f("vgg", "VGG", "ขนาดแหล่งจ่ายไบแอสเกต", "voltage", 1.0, "V")


FIELDS: dict[str, list[Field]] = {
    "self": [_VDD(), _RD(), _RS(), _RG(), _IDSS(), _VP()],
    "divider": [_VDD(), _R1(), _R2(), _RD(), _RS(), _IDSS(), _VP()],
    "fixed": [_VDD(), _VGG(), _RD(), _RG(), _IDSS(), _VP()],
}

_ORDER = ("vdd", "rd", "rs", "rg", "r1", "r2", "vgg", "idss", "vp")


def units_for(kind: str) -> tuple[tuple[str, str, float], ...]:
    return _UNIT_SETS[kind]


def defaults(mode: str) -> dict[str, dict[str, str]]:
    """Default raw values for the form (value + unit code)."""
    out: dict[str, dict[str, str]] = {}
    for field in FIELDS[mode]:
        out[field.key] = {
            "value": _trim(field.default / _factor(field.kind, field.default_unit)),
            "unit": field.default_unit,
        }
    return out


def _factor(kind: str, unit_code: str) -> float:
    for code, _label, factor in _UNIT_SETS[kind]:
        if code == unit_code:
            return factor
    raise ValueError(f"unknown unit {unit_code!r} for {kind}")


def _trim(value: float) -> str:
    text = f"{value:.6g}"
    return text


def parse_form(mode: str, form: dict[str, str]) -> tuple[Bias | None, dict[str, str], dict[str, dict[str, str]]]:
    """Parse a submitted form.

    Returns ``(bias, errors, values)``. ``values`` always mirrors what the user
    typed so a failed submit can be re-rendered without losing input.
    """
    errors: dict[str, str] = {}
    values: dict[str, dict[str, str]] = {}

    if mode not in MODES:
        return None, {"mode": MESSAGES["mode_invalid"]}, defaults("self")

    numbers: dict[str, float] = {}
    for field in FIELDS[mode]:
        raw = (form.get(field.key) or "").strip()
        unit = (form.get(f"{field.key}_unit") or field.default_unit).strip()
        if unit not in {code for code, _l, _fct in _UNIT_SETS[field.kind]}:
            unit = field.default_unit
        values[field.key] = {"value": raw, "unit": unit}

        if not raw:
            errors[field.key] = MESSAGES["number_invalid"]
            continue
        try:
            number = float(raw)
        except ValueError:
            errors[field.key] = MESSAGES["number_invalid"]
            continue
        numbers[field.key] = number * _factor(field.kind, unit)

    if errors:
        return None, errors, values

    if numbers["vdd"] <= 0:
        errors["vdd"] = MESSAGES["vdd_positive"]
    for key in ("rd", "rs", "rg", "r1", "r2"):
        if key in numbers and numbers[key] <= 0:
            errors[key] = MESSAGES[f"{key}_positive"]
    if numbers["idss"] <= 0:
        errors["idss"] = MESSAGES["idss_positive"]
    if numbers["vp"] >= 0:
        errors["vp"] = MESSAGES["vp_negative"]
    if "vgg" in numbers and numbers["vgg"] < 0:
        errors["vgg"] = MESSAGES["vgg_nonnegative"]

    if errors:
        return None, errors, values

    bias = Bias(
        mode=mode,
        vdd=numbers["vdd"],
        rd=numbers["rd"],
        rs=numbers.get("rs", 0.0),
        rg=numbers.get("rg", 1e6),
        r1=numbers.get("r1", 0.0),
        r2=numbers.get("r2", 0.0),
        vgg=numbers.get("vgg", 0.0),
        idss=numbers["idss"],
        vp=numbers["vp"],
    )
    return bias, {}, values
