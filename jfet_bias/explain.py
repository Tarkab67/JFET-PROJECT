"""Step-by-step explanation of how the Q point follows from the equations."""

from __future__ import annotations

from .formatting import format_value
from .solver import (
    Bias,
    CUTOFF,
    EMOSFET,
    JFET,
    OHMIC,
    SATURATION,
    OperatingPoint,
    gate_voltage,
)


def _v(value: float) -> str:
    return format_value(value, "voltage")


def _i(value: float) -> str:
    return format_value(value, "current")


def _r(value: float) -> str:
    return format_value(value, "resistance")


def _k(value: float) -> str:
    return format_value(value, "kparam")


def _model_current(bias: Bias, op: OperatingPoint) -> float:
    if bias.device == EMOSFET:
        if op.region == SATURATION:
            return bias.k * (op.vgs - bias.vt) ** 2
        return bias.k * (2.0 * (op.vgs - bias.vt) * op.vds - op.vds ** 2)
    if op.region == SATURATION:
        return bias.idss * (1.0 - op.vgs / bias.vp) ** 2
    kt = bias.idss / (bias.vp * bias.vp)
    return kt * (2.0 * (op.vgs - bias.vp) * op.vds - op.vds ** 2)


def _device_step(bias: Bias, op: OperatingPoint) -> str:
    if op.region == CUTOFF:
        if bias.device == EMOSFET:
            return (
                f"VGS = {_v(op.vgs)} ≤ VT = {_v(bias.vt)} ⇒ ID = 0 ตามเงื่อนไข Cutoff "
                "ของ e-MOSFET (ID = K(VGS − VT)² ใช้เมื่อ VGS > VT)"
            )
        return (
            f"VGS = {_v(op.vgs)} ≤ VP = {_v(bias.vp)} ⇒ อยู่นอกช่วงนำกระแสของ Shockley "
            "(ID = IDSS(1 − VGS/VP)² ใช้เมื่อ VGS > VP)"
        )
    if op.model == "triode":
        if bias.device == EMOSFET:
            return (
                f"ID = K[2(VGS − VT)·VDS − VDS²] โดย K = {_k(bias.k)}; "
                f"แทน VGS = {_v(op.vgs)}, VDS = {_v(op.vds)} ⇒ ID = {_i(op.id)} "
                "(สมการอิ่มตัวไม่ผ่านเงื่อนไข VDS ≥ VDS(sat) จึงใช้โมเดลโซน ohmic)"
            )
        kt = bias.idss / (bias.vp * bias.vp)
        return (
            f"ID = k[2(VGS − VP)·VDS − VDS²] โดย k = IDSS/VP² = {_k(kt)}; "
            f"แทน VGS = {_v(op.vgs)}, VDS = {_v(op.vds)} ⇒ ID = {_i(op.id)} "
            "(Shockley แบบอิ่มตัวไม่ผ่านเงื่อนไข VDS ≥ VDS(sat) จึงใช้โมเดลโซน ohmic)"
        )
    if bias.device == EMOSFET:
        return (
            f"ID = K(VGS − VT)² = {_k(bias.k)} × (VGS − {_v(bias.vt)})² "
            "(Square-law, saturation; ใช้เมื่อ VGS > VT และ VDS ≥ VGS − VT)"
        )
    return (
        f"ID = IDSS(1 − VGS/VP)² = {_i(bias.idss)} × "
        f"(1 − VGS/({_v(bias.vp)}))² "
        "(Shockley, saturation; ใช้เมื่อ VP < VGS และ VDS ≥ VGS − VP)"
    )


def _bias_step(bias: Bias) -> str:
    if bias.mode == "fixed":
        if bias.device == JFET:
            return (
                f"RS = 0 ⇒ VGS = −VGG = −({_v(bias.vgg)}) = {_v(-bias.vgg)}; "
                "VG = VGS (ซอร์สอยู่ที่กราวด์)"
            )
        return f"RS = 0 ⇒ VGS = VG = {_v(bias.vg)} (เกตหุ้มฉนวน IG = 0)"
    if bias.mode == "self":
        return (
            f"VG = 0 (RG ต่อกราวด์ และ IG = 0) ⇒ VGS = −ID·RS = −ID × {_r(bias.rs)}"
        )
    if bias.mode == "divider":
        vg = gate_voltage(bias)
        return (
            f"VG = VDD·R2/(R1 + R2) = {_v(bias.vdd)} × {_r(bias.r2)} / "
            f"({_r(bias.r1)} + {_r(bias.r2)}) = {_v(vg)}; "
            f"VGS = VG − ID·RS = {_v(vg)} − ID × {_r(bias.rs)}"
        )
    return (
        "IG = 0 ⇒ ไม่มีแรงดันตกคร่อม RG: VG = VD; "
        f"VGS = VD − VS = VDD − ID·RD = {_v(bias.vdd)} − ID × {_r(bias.rd)} (RS = 0)"
    )


def _result_step(bias: Bias, op: OperatingPoint) -> str:
    if op.region == CUTOFF:
        return (
            f"ID = 0 ⇒ VGS = {_v(op.vgs)}, VDS = VDD = {_v(op.vds)} "
            "(อุปกรณ์ไม่นำกระแส จึงไม่มีกระแสไหลใน RD/RS)"
        )
    model_id = _model_current(bias, op)
    if op.region == OHMIC:
        detail = (
            f"แก้สมการโซน ohmic ร่วมกับความสัมพันธ์ไบแอสได้ ID = {_i(op.id)}, "
            f"VGS = {_v(op.vgs)}; แทนกลับในสมการอุปกรณ์ได้ {_i(model_id)} ✓"
        )
    elif bias.mode == "fixed":
        detail = (
            f"แทน VGS = {_v(op.vgs)} ในสมการอุปกรณ์ได้ ID = {_i(op.id)} "
            f"(ตรวจ: {_i(model_id)} ✓)"
        )
    else:
        detail = (
            f"แก้สมการอุปกรณ์ร่วมกับความสัมพันธ์ไบแอส (quadratic) แล้วเลือกรากที่ "
            f"ID ≥ 0, VGS > {'VT' if bias.device == EMOSFET else 'VP'} และ "
            f"VDS ≥ VDS(sat) ได้ ID = {_i(op.id)}, VGS = {_v(op.vgs)}; "
            f"ตรวจกับสมการอุปกรณ์: {_i(model_id)} ✓"
        )
    return detail


def _check_step(bias: Bias, op: OperatingPoint) -> str:
    if bias.device == EMOSFET:
        symbol, threshold = "VT", bias.vt
    else:
        symbol, threshold = "VP", bias.vp
    nodes = (
        f"โหนด: VG = {_v(op.vg)}, VD = {_v(op.vd)}, VS = {_v(op.vs)}; "
        f"VGS = VG − VS = {_v(op.vgs)} ✓, VDS = VD − VS = {_v(op.vds)} ✓"
    )
    if op.region == CUTOFF:
        return (
            f"VGS = {_v(op.vgs)} ≤ {symbol} = {_v(threshold)} ⇒ อยู่ใน Cutoff "
            f"(ไม่ใช้สมการนำกระแส); {nodes}"
        )
    total_res = bias.rd if bias.mode == "feedback" else bias.rd + bias.rs
    vds_check = (
        f"VDS = VDD − ID·(RD + RS) = {_v(op.vdd)} − {_i(op.id)} × {_r(total_res)} "
        f"= {_v(op.vds)}"
    )
    if op.region == OHMIC:
        zone = (
            f"< VDS(sat) = VGS − {symbol} = {_v(op.vds_sat)} ⇒ โซน ohmic "
            "(ไม่ใช่อิ่มตัว; ใช้โมเดลโซน ohmic และต้องเตือน)"
        )
    else:
        zone = (
            f"≥ VDS(sat) = VGS − {symbol} = {_v(op.vds_sat)} ⇒ อยู่ในโซนอิ่มตัว "
            "(saturation) แบบจำลองใช้ได้"
        )
    return f"{vds_check} {zone}; {nodes}"


def explain(bias: Bias, op: OperatingPoint) -> list[dict[str, str]]:
    """Return the equation, substitution and validity check behind ``op``."""
    return [
        {"title": "สมการอุปกรณ์", "detail": _device_step(bias, op)},
        {"title": "ความสัมพันธ์ไบแอส", "detail": _bias_step(bias)},
        {"title": "จุดตัดสมการ (Q-point)", "detail": _result_step(bias, op)},
        {"title": "ตรวจโซนและโหนด", "detail": _check_step(bias, op)},
    ]
