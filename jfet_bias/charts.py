"""Chart series for the two characteristic graphs (units: V and mA)."""

from __future__ import annotations

from .solver import Bias, CUTOFF, OperatingPoint, gate_voltage

POINTS = 121


def _ma(amps: float) -> float:
    return amps * 1000.0


def transfer_series(op: OperatingPoint, bias: Bias) -> dict:
    """ID-VGS curve, the bias line and the Q point."""
    vp, idss = bias.vp, bias.idss
    curve = []
    for i in range(POINTS):
        vgs = vp + (0.0 - vp) * i / (POINTS - 1)
        id_ma = _ma(idss * (1.0 - vgs / vp) ** 2)
        curve.append([round(vgs, 4), round(id_ma, 5)])

    gate = gate_voltage(bias)
    bias_line = []
    if bias.mode == "fixed":
        vgs = -bias.vgg
        bias_line = [[vgs, 0.0], [vgs, round(_ma(idss) * 1.05, 5)]]
    else:
        for i in range(2):
            vgs = vp * i
            if bias.mode == "self":
                id_a = -vgs / bias.rs
            else:
                id_a = (gate - vgs) / bias.rs
            bias_line.append([vgs, round(_ma(max(id_a, 0.0)), 5)])

    return {
        "curve": curve,
        "bias_line": bias_line,
        "q": [round(op.vgs, 4), round(_ma(op.id), 5)],
        "vgs_zero": 0.0,
        "idss": round(_ma(idss), 5),
    }


def output_series(op: OperatingPoint, bias: Bias) -> dict:
    """ID-VDS family, the DC load line, VDS(sat) and the Q point."""
    k = bias.idss / (bias.vp * bias.vp)
    rt = bias.rd + bias.rs
    curves = []
    for fraction in (0.0, 0.25, 0.5, 0.75):
        vgs = bias.vp * fraction
        points = []
        vds_sat = vgs - bias.vp
        for i in range(POINTS):
            vds = bias.vdd * i / (POINTS - 1)
            if vds <= vds_sat:
                id_a = k * (2.0 * (vgs - bias.vp) * vds - vds * vds)
            else:
                id_a = bias.idss * (1.0 - vgs / bias.vp) ** 2
            points.append([round(vds, 4), round(_ma(max(id_a, 0.0)), 5)])
        curves.append({"label": f"VGS = {vgs if vgs else 0.0:.2f} V", "points": points})

    return {
        "curves": curves,
        "load_line": [[0.0, round(_ma(bias.vdd / rt), 5)], [round(bias.vdd, 4), 0.0]],
        "vds_sat": round(op.vds_sat, 4),
        "q": [round(op.vds, 4), round(_ma(op.id), 5)],
        "cutoff": op.region == CUTOFF,
    }


def build_chart_data(op: OperatingPoint, bias: Bias) -> dict:
    return {
        "transfer": transfer_series(op, bias),
        "output": output_series(op, bias),
        "mode": bias.mode,
    }
