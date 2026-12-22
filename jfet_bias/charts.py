"""Chart series for the two characteristic graphs (units: V and mA)."""

from __future__ import annotations

from .formatting import format_value
from .solver import (
    Bias,
    CUTOFF,
    DMOSFET,
    EMOSFET,
    JFET,
    OperatingPoint,
    gate_voltage,
)

POINTS = 121


def _ma(amps: float) -> float:
    return amps * 1000.0


def _round(values: list[float], digits: int = 4) -> list[float]:
    return [round(value, digits) for value in values]


def transfer_current(bias: Bias, vgs: float) -> float:
    """Device transfer current in saturation (A); 0 below threshold."""
    if bias.device == EMOSFET:
        if vgs <= bias.vt:
            return 0.0
        return bias.k * (vgs - bias.vt) ** 2
    if vgs <= bias.vp:
        return 0.0
    return bias.idss * (1.0 - vgs / bias.vp) ** 2


def device_current(bias: Bias, vgs: float, vds: float) -> float:
    """Drain current (A) from the device model for arbitrary VGS and VDS."""
    if vds <= 0:
        return 0.0
    if bias.device == EMOSFET:
        if vgs <= bias.vt:
            return 0.0
        vov = vgs - bias.vt
        if vds < vov:
            return bias.k * (2.0 * vov * vds - vds * vds)
        return bias.k * vov * vov
    if vgs <= bias.vp:
        return 0.0
    k = bias.idss / (bias.vp * bias.vp)
    vov = vgs - bias.vp
    if vds < vov:
        return k * (2.0 * vov * vds - vds * vds)
    return bias.idss * (1.0 - vgs / bias.vp) ** 2


def _transfer_bounds(op: OperatingPoint, bias: Bias) -> tuple[float, float]:
    if bias.device == EMOSFET:
        x_min = min(0.0, op.vgs - 0.25) if op.vgs < 0 else 0.0
        x_max = max(1.0, 2.0 * abs(bias.vt), op.vgs * 1.25)
        return x_min, x_max
    x_min = min(bias.vp, op.vgs)
    if op.vgs < bias.vp:
        x_min = op.vgs - 0.25
    if bias.device == DMOSFET:
        x_max = max(0.5, 0.5 * abs(bias.vp), op.vgs * 1.25 if op.vgs > 0 else 0.0)
    else:
        x_max = 0.5
    return x_min, x_max


def transfer_series(op: OperatingPoint, bias: Bias) -> dict:
    """ID-VGS curve, the bias line and the Q point."""
    x_min, x_max = _transfer_bounds(op, bias)
    curve: list[list[float]] = []
    for i in range(POINTS):
        vgs = x_min + (x_max - x_min) * i / (POINTS - 1)
        curve.append([round(vgs, 4), round(_ma(transfer_current(bias, vgs)), 5)])

    curve_max = max(point[1] for point in curve) / 1000.0
    y_top = max(curve_max, op.id, 1e-9) * 1.05
    y_top_ma = round(_ma(y_top), 5)

    if bias.mode == "fixed":
        vgs_fixed = -bias.vgg if bias.device == JFET else bias.vg
        bias_line = [[round(vgs_fixed, 4), 0.0], [round(vgs_fixed, 4), y_top_ma]]
        bias_label = f"Bias: VGS = {format_value(vgs_fixed, 'voltage')}"
    elif bias.mode == "self":
        bias_line = [[0.0, 0.0], [round(-y_top * bias.rs, 4), y_top_ma]]
        bias_label = f"Bias: VGS = −ID·RS (RS = {format_value(bias.rs, 'resistance')})"
    elif bias.mode == "divider":
        vg = gate_voltage(bias)
        bias_line = [
            [round(vg, 4), 0.0],
            [round(vg - y_top * bias.rs, 4), y_top_ma],
        ]
        bias_label = (
            f"Bias: VGS = VG − ID·RS (VG = {format_value(vg, 'voltage')}, "
            f"RS = {format_value(bias.rs, 'resistance')})"
        )
    else:  # feedback
        bias_line = [
            [round(bias.vdd, 4), 0.0],
            [round(bias.vdd - y_top * bias.rd, 4), y_top_ma],
        ]
        bias_label = "Bias: VGS = VD = VDD − ID·RD"

    if bias.device == EMOSFET:
        curve_label = (
            f"ID = K(VGS − VT)² = {format_value(bias.k, 'kparam')}·"
            f"(VGS − {format_value(bias.vt, 'voltage')})²"
        )
    else:
        curve_label = (
            "ID = IDSS(1 − VGS/VP)² = "
            f"{format_value(bias.idss, 'current')}·"
            f"(1 − VGS/({format_value(bias.vp, 'voltage')}))²"
        )

    return {
        "curve": curve,
        "bias_line": bias_line,
        "q": [round(op.vgs, 4), round(_ma(op.id), 5)],
        "x_min": round(x_min, 4),
        "x_max": round(x_max, 4),
        "y_max": y_top_ma,
        "curve_label": curve_label,
        "bias_label": bias_label,
        "idss": round(_ma(bias.idss), 5),
    }


def _family_vgs(op: OperatingPoint, bias: Bias) -> list[float]:
    if bias.device == EMOSFET:
        base = max(op.vgs - bias.vt, 1.0) if op.region != CUTOFF else max(abs(bias.vt), 1.0)
        values = [bias.vt + fraction * base for fraction in (0.25, 0.5, 0.75, 1.0)]
    elif bias.device == DMOSFET:
        values = [0.75 * bias.vp, 0.5 * bias.vp, 0.0, -0.5 * bias.vp]
    else:
        values = [0.0, 0.25 * bias.vp, 0.5 * bias.vp, 0.75 * bias.vp]

    if op.region != CUTOFF and all(abs(op.vgs - value) > 1e-6 for value in values):
        if bias.device == EMOSFET and op.vgs > bias.vt:
            values.append(op.vgs)
        elif bias.device != EMOSFET:
            values.append(op.vgs)
    return sorted(set(round(value, 6) for value in values))


def output_series(op: OperatingPoint, bias: Bias) -> dict:
    """ID-VDS family, the DC load line, VDS(sat) and the Q point."""
    total_res = bias.rd if bias.mode == "feedback" else bias.rd + bias.rs
    i_max = bias.vdd / total_res
    family = _family_vgs(op, bias)

    curves = []
    for vgs in family:
        points = []
        for i in range(POINTS):
            vds = bias.vdd * i / (POINTS - 1)
            points.append([round(vds, 4), round(_ma(device_current(bias, vgs, vds)), 5)])
        curves.append({"label": f"VGS = {vgs:.3g} V", "points": points})

    peak_ma = max(
        [point[1] for curve in curves for point in curve["points"]] + [_ma(i_max), _ma(op.id)]
    )
    y_max = round(peak_ma * 1.1, 5)

    return {
        "curves": curves,
        "load_line": [[0.0, round(_ma(i_max), 5)], [round(bias.vdd, 4), 0.0]],
        "vds_sat": round(op.vds_sat, 4),
        "vds_sat_y": y_max,
        "q": [round(op.vds, 4), round(_ma(op.id), 5)],
        "y_max": y_max,
        "cutoff": op.region == CUTOFF,
        "vds_sat_label": (
            "VDS(sat) = VGS − VT" if bias.device == EMOSFET else "VDS(sat) = VGS − VP"
        ),
    }


def build_chart_data(op: OperatingPoint, bias: Bias) -> dict:
    return {
        "transfer": transfer_series(op, bias),
        "output": output_series(op, bias),
        "mode": bias.mode,
        "device": bias.device,
    }
