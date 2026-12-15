"""Tier-2 operating-region warnings (numbers stay visible)."""

from __future__ import annotations

from .formatting import format_value
from .solver import CUTOFF, OHMIC, OperatingPoint


def warnings_for(op: OperatingPoint) -> list[dict[str, str]]:
    """Return theory-based notes about where the Q point sits."""
    notes: list[dict[str, str]] = []

    if op.region == CUTOFF:
        notes.append({
            "code": "cutoff",
            "level": "warning",
            "text": (
                f"จุด Q อยู่โซน cutoff: VGS = {format_value(op.vgs, 'voltage')} "
                f"≤ VGS(off) = {format_value(op.vp, 'voltage')} ⇒ ID = 0 ตาม Shockley"
            ),
        })
        return notes

    if op.region == OHMIC:
        notes.append({
            "code": "ohmic",
            "level": "warning",
            "text": (
                f"VDS = {format_value(op.vds, 'voltage')} < VDS(sat) = VGS − VP = "
                f"{format_value(op.vds_sat, 'voltage')} ⇒ จุด Q อยู่โซน ohmic (ไม่ใช่อิ่มตัว) "
                f"ตัวเลขคำนวณด้วยโมเดลโซน ohmic และ gm = 2·k·VDS"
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

    if abs(op.vgs) < 1e-9 and op.region != CUTOFF:
        notes.append({
            "code": "vgs_zero",
            "level": "info",
            "text": "VGS = 0 พอดี ⇒ ID = IDSS (กระแสสูงสุดของอุปกรณ์) — ไม่ใช่ error แต่ควรรู้ตัว",
        })

    return notes
