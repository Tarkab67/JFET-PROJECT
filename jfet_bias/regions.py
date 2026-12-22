"""Tier-2 operating-region warnings (numbers stay visible)."""

from __future__ import annotations

from .formatting import format_value
from .solver import CUTOFF, DMOSFET, EMOSFET, OHMIC, OperatingPoint


def warnings_for(op: OperatingPoint) -> list[dict[str, str]]:
    """Return theory-based notes about where the Q point sits."""
    notes: list[dict[str, str]] = []

    if op.region == CUTOFF:
        if op.device == EMOSFET:
            text = (
                f"จุด Q อยู่โซน Cutoff: VGS = {format_value(op.vgs, 'voltage')} "
                f"≤ VT = {format_value(op.vt, 'voltage')} ⇒ ID = 0, "
                f"VDS = VDD = {format_value(op.vdd, 'voltage')} "
                "(e-MOSFET ยังไม่นำกระแส จึงยังไม่ใช้สมการ ID = K(VGS − VT)²)"
            )
        elif op.device == DMOSFET:
            text = (
                f"จุด Q อยู่โซน cutoff: VGS = {format_value(op.vgs, 'voltage')} "
                f"≤ VP = VGS(off) = {format_value(op.vp, 'voltage')} ⇒ ID = 0 ตาม Shockley"
            )
        else:
            text = (
                f"จุด Q อยู่โซน cutoff: VGS = {format_value(op.vgs, 'voltage')} "
                f"≤ VGS(off) = {format_value(op.vp, 'voltage')} ⇒ ID = 0 ตาม Shockley"
            )
        notes.append({"code": "cutoff", "level": "warning", "text": text})
        return notes

    if op.region == OHMIC:
        if op.device == EMOSFET:
            sat_symbol, gm_form = "VGS − VT", "gm = 2·K·VDS"
        else:
            sat_symbol, gm_form = "VGS − VP", "gm = 2·k·VDS"
        notes.append({
            "code": "ohmic",
            "level": "warning",
            "text": (
                f"VDS = {format_value(op.vds, 'voltage')} < VDS(sat) = {sat_symbol} = "
                f"{format_value(op.vds_sat, 'voltage')} ⇒ จุด Q อยู่โซน ohmic (ไม่ใช่อิ่มตัว) "
                f"ตัวเลขคำนวณด้วยโมเดลโซน ohmic และ {gm_form}"
            ),
        })

    if op.vds <= 0:
        notes.append({
            "code": "vds_nonpositive",
            "level": "danger",
            "text": (
                f"VDS = {format_value(op.vds, 'voltage')} ≤ 0 เป็นไปไม่ได้กับแหล่งจ่ายบวก: "
                "RD+RS ใหญ่เกินหรือ VDD ต่ำเกิน"
            ),
        })

    if abs(op.vds_sat) < 1e-9:
        notes.append({
            "code": "saturation_boundary",
            "level": "warning",
            "text": "VDS = VDS(sat) พอดี — จุด Q อยู่บนเส้นแบ่งโซนอิ่มตัว/ohmic",
        })

    if abs(op.vgs) < 1e-9 and op.device != EMOSFET:
        notes.append({
            "code": "vgs_zero",
            "level": "info",
            "text": "VGS = 0 พอดี ⇒ ID = IDSS (กระแสสูงสุดของอุปกรณ์) — ไม่ใช่ error แต่ควรรู้ตัว",
        })

    if op.device == DMOSFET and op.vgs > 1e-9:
        notes.append({
            "code": "dmosfet_enhancement",
            "level": "info",
            "text": (
                f"VGS = {format_value(op.vgs, 'voltage')} > 0: d-MOSFET ทำงานฝั่ง enhancement "
                f"ได้เพราะเกตหุ้มฉนวน ⇒ ID = {format_value(op.id, 'current')} > "
                f"IDSS = {format_value(op.idss, 'current')} ตาม Shockley"
            ),
        })

    return notes
