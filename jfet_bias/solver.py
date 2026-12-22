"""DC bias solver for n-channel JFET, d-MOSFET and e-MOSFET circuits.

Pure functions only: no Flask, no formatting. All quantities are SI
(volts, amps, ohms, A/V²). The solver returns an operating point tagged with
the region and the model that produced it, or raises :class:`SolverError`
when no theoretically consistent point exists.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

SATURATION = "saturation"
OHMIC = "ohmic"
CUTOFF = "cutoff"

JFET = "jfet"
DMOSFET = "dmosfet"
EMOSFET = "emosfet"
DEVICES = (JFET, DMOSFET, EMOSFET)
DEVICE_LABELS = {
    JFET: "JFET",
    DMOSFET: "d-MOSFET",
    EMOSFET: "e-MOSFET",
}

MODES = ("fixed", "self", "divider", "feedback")
MODE_LABELS = {
    "fixed": "Fixed bias",
    "self": "Self-bias",
    "divider": "Voltage-divider bias",
    "feedback": "Drain-feedback bias",
}
DEVICE_MODES = {
    JFET: ("fixed", "self", "divider"),
    DMOSFET: ("fixed", "self", "divider"),
    EMOSFET: ("fixed", "divider", "feedback"),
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
    idss: float = 0.0
    vp: float = 0.0
    rs: float = 0.0
    rg: float = 1e6
    r1: float = 0.0
    r2: float = 0.0
    vgg: float = 0.0
    vg: float = 0.0
    vt: float = 0.0
    k: float = 0.0
    device: str = JFET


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
    device: str = JFET
    vt: float = 0.0
    k: float = 0.0

    @property
    def is_saturation(self) -> bool:
        return self.region == SATURATION

    @property
    def threshold(self) -> float:
        """VGS at which the channel turns off (VP or VT)."""
        return self.vt if self.device == EMOSFET else self.vp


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
    """Fixed gate potential set by the bias network (V).

    Feedback bias has no fixed gate potential (VG = VD follows the drain
    current); callers that need node voltages must use ``_node_voltages``.
    """
    if bias.mode == "divider":
        return bias.vdd * bias.r2 / (bias.r1 + bias.r2)
    if bias.mode == "fixed":
        if bias.device == JFET:
            return -bias.vgg
        return bias.vg
    return 0.0


def _threshold(bias: Bias) -> float:
    return bias.vt if bias.device == EMOSFET else bias.vp


def _triode_k(bias: Bias) -> float:
    if bias.device == EMOSFET:
        return bias.k
    return bias.idss / (bias.vp * bias.vp)


def _node_voltages(bias: Bias, current: float) -> tuple[float, float, float, float, float, float]:
    """Return (vg, vs, vgs, vd, vds, vds_sat) for a given drain current."""
    if bias.mode == "feedback":
        vg = bias.vdd - current * bias.rd
        vs = 0.0
    else:
        vg = gate_voltage(bias)
        vs = current * bias.rs
    vgs = vg - vs
    vd = bias.vdd - current * bias.rd
    vds = vd - vs
    vds_sat = vgs - _threshold(bias)
    return vg, vs, vgs, vd, vds, vds_sat


def _operating_point(bias: Bias, region: str, model: str, current: float) -> OperatingPoint:
    vg, vs, vgs, vd, vds, vds_sat = _node_voltages(bias, current)

    if region == CUTOFF or current <= _TOL:
        gm = 0.0
        gds = 0.0
    elif bias.device == EMOSFET:
        if region == SATURATION:
            gm = 2.0 * sqrt(max(bias.k * current, 0.0))
            gds = 0.0
        else:  # ohmic / triode
            gm = 2.0 * bias.k * vds
            gds = 2.0 * bias.k * (vgs - bias.vt - vds)
    else:
        k = bias.idss / (bias.vp * bias.vp)
        if region == SATURATION:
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
        device=bias.device,
        vt=bias.vt,
        k=bias.k,
    )


def _is_cutoff(bias: Bias) -> bool:
    """True when the bias network holds VGS at or below the device threshold."""
    if bias.mode in ("fixed", "divider"):
        return gate_voltage(bias) <= _threshold(bias) + _TOL
    if bias.mode == "feedback":
        return bias.vdd <= bias.vt + _TOL
    return False


def _solve_saturation(bias: Bias) -> tuple[float | None, float | None]:
    """Return ``(current, forward_vgs)``; ``forward_vgs`` flags JFET VGS > 0."""
    device, mode = bias.device, bias.mode
    candidates: list[float] = []

    if mode == "fixed":
        gate = gate_voltage(bias)
        if device == EMOSFET:
            candidates = [bias.k * (gate - bias.vt) ** 2]
        else:
            candidates = [bias.idss * (1.0 - gate / bias.vp) ** 2]
    elif mode == "self":
        a = bias.idss * (bias.rs / bias.vp) ** 2
        b = 2.0 * bias.idss * (bias.rs / bias.vp) - 1.0
        c = bias.idss
        candidates = _roots(a, b, c)
    elif mode == "divider":
        gate = gate_voltage(bias)
        if device == EMOSFET:
            u = gate - bias.vt
            a = bias.k * bias.rs * bias.rs
            b = -2.0 * bias.k * u * bias.rs - 1.0
            c = bias.k * u * u
        else:
            u = 1.0 - gate / bias.vp
            m = bias.rs / bias.vp
            a = bias.idss * m * m
            b = 2.0 * bias.idss * u * m - 1.0
            c = bias.idss * u * u
        candidates = _roots(a, b, c)
    else:  # feedback: e-MOSFET only, VGS = VDD - ID*RD (RS = 0)
        u = bias.vdd - bias.vt
        a = bias.k * bias.rd * bias.rd
        b = -2.0 * bias.k * u * bias.rd - 1.0
        c = bias.k * u * u
        candidates = _roots(a, b, c)

    threshold = _threshold(bias)
    forward_vgs: float | None = None
    for current in candidates:
        if current < -_TOL:
            continue
        current = max(current, 0.0)
        _vg, _vs, vgs, _vd, vds, vds_sat = _node_voltages(bias, current)
        if vgs <= threshold + _TOL:
            continue
        if device == JFET and vgs > _TOL:
            forward_vgs = vgs if forward_vgs is None else min(forward_vgs, vgs)
            continue
        if vds < -1e-9 or vds < vds_sat - 1e-9:
            continue
        return current, forward_vgs
    return None, forward_vgs


def _solve_triode(bias: Bias) -> tuple[float | None, float | None]:
    """Solve ID = kt*[2*(VGS - Vth)*VDS - VDS²] for the ohmic root."""
    kt = _triode_k(bias)
    threshold = _threshold(bias)
    if bias.mode == "feedback":
        gate, source_res, total_res = bias.vdd, bias.rd, bias.rd
    else:
        gate, source_res, total_res = gate_voltage(bias), bias.rs, bias.rd + bias.rs

    a_val = gate - threshold
    vdd = bias.vdd
    a = kt * (2.0 * source_res * total_res - total_res * total_res)
    b = kt * (-2.0 * a_val * total_res - 2.0 * source_res * vdd + 2.0 * vdd * total_res) - 1.0
    c = kt * (2.0 * a_val * vdd - vdd * vdd)

    forward_vgs: float | None = None
    for current in _roots(a, b, c):
        if current < -_TOL:
            continue
        current = max(current, 0.0)
        _vg, _vs, vgs, _vd, vds, vds_sat = _node_voltages(bias, current)
        if vgs <= threshold + _TOL:
            continue
        if bias.device == JFET and vgs > _TOL:
            forward_vgs = vgs if forward_vgs is None else min(forward_vgs, vgs)
            continue
        if vds < -1e-9 or vds > vds_sat + 1e-9:
            continue
        return current, forward_vgs
    return None, forward_vgs


def _no_operating_point_text(bias: Bias) -> str:
    if bias.device == EMOSFET:
        return (
            "ไม่พบจุดทำงานที่สอดคล้องทั้งวงจรไบแอสและโมเดล e-MOSFET: ไม่มีรากที่ "
            "ID ≥ 0, VGS > VT และ VDS ≥ VGS − VT (saturation) หรือ 0 ≤ VDS ≤ VGS − VT "
            "(ohmic) — ลองตรวจ RS / R1 / R2 / RD / VT / K อีกครั้ง"
        )
    if bias.device == DMOSFET:
        return (
            "ไม่พบจุดทำงานที่สอดคล้องทั้งวงจรไบแอสและโมเดล d-MOSFET: ไม่มีรากที่ "
            "ID ≥ 0, VGS > VP และ VDS ≥ VGS − VP (saturation) หรือ 0 ≤ VDS ≤ VGS − VP "
            "(ohmic) — ลองตรวจ RS / R1 / R2 / RD อีกครั้ง"
        )
    return (
        "ไม่พบจุดทำงานที่สอดคล้องทั้งวงจรไบแอสและโมเดล JFET: ไม่มีรากที่ "
        "0 ≤ ID ≤ IDSS, VGS ≤ 0 และ VDS อยู่ในช่วงที่โมเดลใช้ได้ — "
        "ลองตรวจ RS / R1 / R2 / RD อีกครั้ง"
    )


def solve(bias: Bias) -> OperatingPoint:
    """Return the operating point, or raise :class:`SolverError`."""
    if bias.device not in DEVICES:
        raise ValueError(f"unknown device: {bias.device}")
    if bias.mode not in DEVICE_MODES[bias.device]:
        raise ValueError(f"unknown mode for {bias.device}: {bias.mode}")

    if _is_cutoff(bias):
        return _operating_point(bias, CUTOFF, "cutoff", 0.0)

    current, forward_vgs = _solve_saturation(bias)
    if current is not None:
        model = "square_law" if bias.device == EMOSFET else "shockley"
        return _operating_point(bias, SATURATION, model, current)

    current, triode_forward = _solve_triode(bias)
    if current is not None:
        return _operating_point(bias, OHMIC, "triode", current)

    forward = forward_vgs if forward_vgs is not None else triode_forward
    if forward is not None:
        raise SolverError(
            "gate_forward",
            f"VGS = {forward:.3f} V > 0: เกต-แชนเนลของ JFET เป็นรอยต่อ pn (ทำตัวเป็นไดโอด) "
            "จึงต้องมี VGS ≤ 0 — โมเดลกำลังสองของ Shockley ใช้กับกรณีนี้ไม่ได้",
        )

    raise SolverError("no_operating_point", _no_operating_point_text(bias))
