"""DC bias solver for an n-channel JFET.

Pure functions only: no Flask, no formatting. All quantities are SI
(volts, amps, ohms). The solver returns an operating point tagged with the
region and the model that produced it, or raises :class:`SolverError` when no
theoretically consistent point exists.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

SATURATION = "saturation"
OHMIC = "ohmic"
CUTOFF = "cutoff"

MODES = ("self", "divider", "fixed")
MODE_LABELS = {
    "self": "Self-bias",
    "divider": "Voltage-divider bias",
    "fixed": "Fixed bias",
}

_TOL = 1e-12


class SolverError(Exception):
    """A result that must not be shown as numbers (spec tier 1b)."""

    def __init__(self, code: str, text: str) -> None:
        super().__init__(text)
        self.code = code
        self.text = text


@dataclass(frozen=True)
class Bias:
    """Normalised inputs of one bias circuit (SI units)."""

    mode: str
    vdd: float
    rd: float
    idss: float
    vp: float
    rs: float = 0.0
    rg: float = 1e6
    r1: float = 0.0
    r2: float = 0.0
    vgg: float = 0.0


@dataclass(frozen=True)
class OperatingPoint:
    mode: str
    region: str
    model: str
    id: float
    vgs: float
    vds: float
    vg: float
    vd: float
    vs: float
    gm: float
    gds: float
    pd: float
    vds_sat: float
    vdd: float
    rd: float
    rs: float
    idss: float
    vp: float

    @property
    def is_saturation(self) -> bool:
        return self.region == SATURATION


def _roots(a: float, b: float, c: float) -> list[float]:
    if abs(a) < 1e-18:
        if abs(b) < 1e-18:
            return []
        return [-c / b]
    disc = b * b - 4 * a * c
    if disc < 0:
        return []
    r = sqrt(disc)
    return sorted(((-b - r) / (2 * a), (-b + r) / (2 * a)))


def gate_voltage(bias: Bias) -> float:
    """Gate potential set by the bias network (V)."""
    if bias.mode == "divider":
        return bias.vdd * bias.r2 / (bias.r1 + bias.r2)
    if bias.mode == "fixed":
        return -bias.vgg
    return 0.0


def _operating_point(bias: Bias, region: str, model: str, current: float) -> OperatingPoint:
    vg = gate_voltage(bias)
    vs = current * bias.rs
    vgs = vg - vs
    vd = bias.vdd - current * bias.rd
    vds = vd - vs
    vds_sat = vgs - bias.vp
    k = bias.idss / (bias.vp * bias.vp)

    if region == CUTOFF or current <= _TOL:
        gm = 0.0
        gds = 0.0
    elif region == SATURATION:
        gm = 2.0 * sqrt(max(bias.idss * current, 0.0)) / abs(bias.vp)
        gds = 0.0
    else:  # ohmic / triode
        gm = 2.0 * k * vds
        gds = 2.0 * k * (vgs - bias.vp - vds)

    return OperatingPoint(
        mode=bias.mode,
        region=region,
        model=model,
        id=current,
        vgs=vgs,
        vds=vds,
        vg=vg,
        vd=vd,
        vs=vs,
        gm=gm,
        gds=gds,
        pd=current * vds,
        vds_sat=vds_sat,
        vdd=bias.vdd,
        rd=bias.rd,
        rs=bias.rs,
        idss=bias.idss,
        vp=bias.vp,
    )


def _solve_saturation(bias: Bias) -> tuple[float | None, float | None]:
    """Return ``(current, forward_vgs)``; ``forward_vgs`` flags VGS > 0."""
    if bias.mode == "fixed":
        if bias.vgg >= abs(bias.vp):
            return None, None
        current = bias.idss * (1.0 - (-bias.vgg) / bias.vp) ** 2
        vds = bias.vdd - current * bias.rd
        vds_sat = -bias.vgg - bias.vp
        if vds >= vds_sat - 1e-9:
            return current, None
        return None, None

    if bias.mode == "self":
        a = bias.idss * (bias.rs / bias.vp) ** 2
        b = 2.0 * bias.idss * (bias.rs / bias.vp) - 1.0
        c = bias.idss
    else:
        vg = gate_voltage(bias)
        u = 1.0 - vg / bias.vp
        m = bias.rs / bias.vp
        a = bias.idss * m * m
        b = 2.0 * bias.idss * u * m - 1.0
        c = bias.idss * u * u

    forward_vgs = None
    for current in _roots(a, b, c):
        if current < -_TOL or current > bias.idss + _TOL:
            continue
        current = max(current, 0.0)
        vs = current * bias.rs
        vgs = gate_voltage(bias) - vs
        if vgs > _TOL:
            forward_vgs = vgs if forward_vgs is None else min(forward_vgs, vgs)
            continue
        vds = bias.vdd - current * (bias.rd + bias.rs)
        if vds >= vgs - bias.vp - 1e-9:
            return current, None
    return None, forward_vgs


def _solve_triode(bias: Bias) -> tuple[float | None, float | None]:
    k = bias.idss / (bias.vp * bias.vp)
    gate = gate_voltage(bias)
    rt = bias.rd + bias.rs
    a = k * (2.0 * bias.rs * rt - rt * rt)
    b = k * (-2.0 * (gate - bias.vp) * rt - 2.0 * bias.rs * bias.vdd + 2.0 * bias.vdd * rt) - 1.0
    c = k * (2.0 * (gate - bias.vp) * bias.vdd - bias.vdd * bias.vdd)

    forward_vgs = None
    for current in _roots(a, b, c):
        if current < -_TOL or current > bias.vdd / rt + _TOL:
            continue
        current = max(current, 0.0)
        vs = current * bias.rs
        vgs = gate - vs
        if vgs > _TOL:
            forward_vgs = vgs if forward_vgs is None else min(forward_vgs, vgs)
            continue
        vds = bias.vdd - current * rt
        vds_sat = vgs - bias.vp
        if -1e-9 <= vds <= vds_sat + 1e-9 and vds <= bias.vdd + _TOL:
            return current, None
    return None, forward_vgs


def solve(bias: Bias) -> OperatingPoint:
    """Return the operating point, or raise :class:`SolverError`."""
    if bias.mode not in MODES:
        raise ValueError(f"unknown mode: {bias.mode}")

    if bias.mode == "fixed" and bias.vgg >= abs(bias.vp):
        return _operating_point(bias, CUTOFF, "cutoff", 0.0)

    current, forward_vgs = _solve_saturation(bias)
    if current is not None:
        return _operating_point(bias, SATURATION, "shockley", current)

    current, triode_forward = _solve_triode(bias)
    if current is not None:
        return _operating_point(bias, OHMIC, "triode", current)

    forward = forward_vgs if forward_vgs is not None else triode_forward
    if forward is not None:
        raise SolverError(
            "gate_forward",
            f"VGS = {forward:.3f} V > 0: เกต-แชนเนลเป็นรอยต่อ pn (ทำตัวเป็นไดโอด) "
            "จึงต้องมี VGS ≤ 0 — โมเดลกำลังสองของ Shockley ใช้กับกรณีนี้ไม่ได้",
        )

    raise SolverError(
        "no_operating_point",
        "ไม่พบจุดทำงานที่สอดคล้องทั้งวงจรไบแอสและโมเดล JFET: ไม่มีรากที่ "
        "0 ≤ ID ≤ IDSS, VGS ≤ 0 และ VDS อยู่ในช่วงที่โมเดลใช้ได้ — "
        "ลองตรวจ RS / R1 / R2 / RD อีกครั้ง",
    )
