"""Input parsing, unit normalisation and tier-1 input rules."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from .solver import Bias, DEVICE_MODES, DEVICES, EMOSFET, JFET

MESSAGES = {
    "number_invalid": "กรุณากรอกตัวเลขในช่อง แล้วเลือกหน่วยจากเมนู",
    "vdd_positive": "แหล่งจ่าย VDD ต้องมากกว่า 0 V",
    "rd_positive": "RD ต้องมากกว่า 0 Ω (R = 0 ไม่ใช่วงจร bias)",
    "rs_positive": "RS ต้องมากกว่า 0 Ω (R = 0 ไม่ใช่วงจร bias)",
    "rg_positive": "RG ต้องมากกว่า 0 Ω",
    "r1_positive": "R1 ต้องมากกว่า 0 Ω",
    "r2_positive": "R2 ต้องมากกว่า 0 Ω",
    "idss_positive": "IDSS คือกระแสอิ่มตัวที่ VGS = 0 ต้องมากกว่า 0",
    "vp_negative": "VP = VGS(off) ของ JFET/d-MOSFET ต้องติดลบ (เช่น −2 V)",
    "vgg_nonnegative": "VGG กรอกเป็นขนาดของแหล่งจ่ายลบ ต้อง ≥ 0",
    "vt_positive": "VT ของ e-MOSFET ต้องมากกว่า 0 V (โหมด enhancement)",
    "k_positive": "K ต้องมากกว่า 0 (เช่น 1 mA/V²)",
    "mode_invalid": "โหมดวงจรไม่ถูกต้อง",
    "device_invalid": "ชนิด FET ไม่ถูกต้อง",
}

_UNIT_SETS = {
    "voltage": (("V", "V", 1.0),),
    "current": (("uA", "µA", 1e-6), ("mA", "mA", 1e-3), ("A", "A", 1.0)),
    "resistance": (("ohm", "Ω", 1.0), ("kohm", "kΩ", 1e3), ("Mohm", "MΩ", 1e6)),
    "kparam": (("uAV2", "µA/V²", 1e-6), ("mAV2", "mA/V²", 1e-3), ("AV2", "A/V²", 1.0)),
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


def _vdd(default: float = 15.0) -> Field:
    return _f("vdd", "VDD", "แรงดันแหล่งจ่าย", "voltage", default, "V", True)


def _idss() -> Field:
    return _f("idss", "IDSS", "กระแสอิ่มตัว (VGS = 0)", "current", 5e-3, "mA", True)


def _vp() -> Field:
    return _f("vp", "VP", "แรงดันตัดยอด VGS(off)", "voltage", -2.0, "V")


def _rd(default: float = 1.5e3) -> Field:
    return _f("rd", "RD", "ตัวต้านทานเดรน", "resistance", default, "kohm", True)


def _rs(default: float = 1e3) -> Field:
    return _f("rs", "RS", "ตัวต้านทานซอร์ส", "resistance", default, "kohm", True)


def _rg() -> Field:
    return _f("rg", "RG", "ตัวต้านทานเกต", "resistance", 1e6, "Mohm", True)


def _r1(default: float = 200e3) -> Field:
    return _f("r1", "R1", "ตัวต้านทาน divider ตัวบน", "resistance", default, "kohm", True)


def _r2(default: float = 18e3) -> Field:
    return _f("r2", "R2", "ตัวต้านทาน divider ตัวล่าง", "resistance", default, "kohm", True)


def _vgg() -> Field:
    return _f("vgg", "VGG", "ขนาดแหล่งจ่ายไบแอสเกต (จ่ายลบ)", "voltage", 1.0, "V")


def _vg(default: float) -> Field:
    return _f("vg", "VG", "แรงดันไบแอสเกต (เทียบกราวด์)", "voltage", default, "V")


def _vt() -> Field:
    return _f("vt", "VT", "แรงดันขีดเริ่ม (threshold)", "voltage", 2.0, "V", True)


def _k(default_a_per_v2: float = 1e-3) -> Field:
    return _f("k", "K", "ค่าคงตัวนำกระแส K", "kparam", default_a_per_v2, "mAV2", True)


FIELDS: dict[tuple[str, str], list[Field]] = {
    # JFET: fixed, self, divider
    (JFET, "fixed"): [_vdd(), _vgg(), _rd(), _rg(), _idss(), _vp()],
    (JFET, "self"): [_vdd(), _rd(), _rs(), _rg(), _idss(), _vp()],
    (JFET, "divider"): [_vdd(), _r1(), _r2(), _rd(), _rs(), _idss(), _vp()],
    # d-MOSFET: fixed, self, divider
    ("dmosfet", "fixed"): [_vdd(), _vg(0.0), _rd(), _rg(), _idss(), _vp()],
    ("dmosfet", "self"): [_vdd(), _rd(), _rs(), _rg(), _idss(), _vp()],
    ("dmosfet", "divider"): [_vdd(), _r1(), _r2(), _rd(), _rs(), _idss(), _vp()],
    # e-MOSFET: fixed, divider, feedback
    (EMOSFET, "fixed"): [_vdd(), _vg(4.0), _rd(2e3), _rg(), _vt(), _k()],
    (EMOSFET, "divider"): [
        _vdd(), _r1(200e3), _r2(100e3), _rd(2e3), _rs(500.0), _vt(), _k(0.5e-3),
    ],
    (EMOSFET, "feedback"): [_vdd(12.0), _rd(2e3), _rg(), _vt(), _k()],
}


def units_for(kind: str) -> tuple[tuple[str, str, float], ...]:
    return _UNIT_SETS[kind]


def defaults(device: str, mode: str) -> dict[str, dict[str, str]]:
    """Default raw values for the form (value + unit code)."""
    out: dict[str, dict[str, str]] = {}
    for field in FIELDS[(device, mode)]:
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


def parse_form(
    device: str, mode: str, form: dict[str, str]
) -> tuple[Bias | None, dict[str, str], dict[str, dict[str, str]]]:
    """Parse a submitted form.

    Returns ``(bias, errors, values)``. ``values`` always mirrors what the user
    typed so a failed submit can be re-rendered without losing input.
    """
    errors: dict[str, str] = {}
    values: dict[str, dict[str, str]] = {}

    if device not in DEVICES:
        return None, {"device": MESSAGES["device_invalid"]}, values
    if mode not in DEVICE_MODES[device]:
        return None, {"mode": MESSAGES["mode_invalid"]}, values

    numbers: dict[str, float] = {}
    for field in FIELDS[(device, mode)]:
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
        if not isfinite(number):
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
    if "idss" in numbers and numbers["idss"] <= 0:
        errors["idss"] = MESSAGES["idss_positive"]
    if "vp" in numbers and numbers["vp"] >= 0:
        errors["vp"] = MESSAGES["vp_negative"]
    if "vgg" in numbers and numbers["vgg"] < 0:
        errors["vgg"] = MESSAGES["vgg_nonnegative"]
    if "vt" in numbers and numbers["vt"] <= 0:
        errors["vt"] = MESSAGES["vt_positive"]
    if "k" in numbers and numbers["k"] <= 0:
        errors["k"] = MESSAGES["k_positive"]

    if errors:
        return None, errors, values

    bias = Bias(
        device=device,
        mode=mode,
        vdd=numbers["vdd"],
        rd=numbers["rd"],
        rs=numbers.get("rs", 0.0),
        rg=numbers.get("rg", 1e6),
        r1=numbers.get("r1", 0.0),
        r2=numbers.get("r2", 0.0),
        vgg=numbers.get("vgg", 0.0),
        vg=numbers.get("vg", 0.0),
        idss=numbers.get("idss", 0.0),
        vp=numbers.get("vp", 0.0),
        vt=numbers.get("vt", 0.0),
        k=numbers.get("k", 0.0),
    )
    return bias, {}, values
