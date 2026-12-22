"""Flask entry point for the FET bias & Q-point analyzer."""

from __future__ import annotations

import json

from flask import Flask, redirect, render_template, request, url_for

from .charts import build_chart_data
from .explain import explain
from .formatting import format_value
from .regions import warnings_for
from .solver import (
    DEVICE_LABELS,
    DEVICE_MODES,
    DEVICES,
    DMOSFET,
    EMOSFET,
    JFET,
    MODE_LABELS,
    Bias,
    SolverError,
    solve,
)
from .validation import FIELDS, defaults, parse_form, units_for

UNIT_LABELS = {
    "V": "V", "uA": "µA", "mA": "mA", "A": "A",
    "ohm": "Ω", "kohm": "kΩ", "Mohm": "MΩ",
    "uAV2": "µA/V²", "mAV2": "mA/V²", "AV2": "A/V²",
}
DEFAULT_MODES = {
    JFET: "self",
    DMOSFET: "fixed",
    EMOSFET: "fixed",
}
REGION_LABELS = {
    "saturation": "โซนอิ่มตัว (saturation)",
    "ohmic": "โซน ohmic (triode)",
    "cutoff": "cutoff",
}
STATUS_LABELS = {
    "saturation": "Model Valid — Saturation (VDS ≥ VDS(sat))",
    "ohmic": "Warning — Ohmic (triode model, not saturation)",
    "cutoff": "Cutoff — ID = 0",
}
MODEL_LABELS = {
    "shockley": "Shockley (saturation)",
    "square_law": "Square-law (saturation)",
    "triode": "triode (ohmic)",
    "cutoff": "cutoff",
}


def _unit_choices(device: str, mode: str) -> dict[str, list[tuple[str, str]]]:
    return {
        field.key: [(code, label) for code, label, _factor in units_for(field.kind)]
        for field in FIELDS[(device, mode)]
    }


def _circuit_values(device: str, mode: str, values: dict[str, dict[str, str]]) -> dict[str, str]:
    out = {}
    for field in FIELDS[(device, mode)]:
        entry = values.get(field.key, {})
        raw = entry.get("value") or "—"
        unit = UNIT_LABELS.get(entry.get("unit", ""), entry.get("unit", ""))
        out[field.key] = f"{raw} {unit}".strip()
    return out


def _result_rows(op) -> list[tuple[str, str, str]]:
    sat_expr = "VGS − VT" if op.device == EMOSFET else "VGS − VP"
    return [
        ("ID", format_value(op.id, "current"), "กระแสเดรน"),
        ("VGS", format_value(op.vgs, "voltage"), "แรงดันเกต–ซอร์ส"),
        ("VDS", format_value(op.vds, "voltage"), "แรงดันเดรน–ซอร์ส"),
        ("VG", format_value(op.vg, "voltage"), "แรงดันเกต"),
        ("VD", format_value(op.vd, "voltage"), "แรงดันเดรน"),
        ("VS", format_value(op.vs, "voltage"), "แรงดันซอร์ส"),
        (f"VDS(sat) = {sat_expr}", format_value(op.vds_sat, "voltage"), "ขอบโซนอิ่มตัว"),
        ("gm", format_value(op.gm, "gm"), "ความชัน small-signal"),
        ("P_D = ID·VDS", format_value(op.pd, "power"), "กำลังสูญเสียที่ FET"),
    ]


def _gate_bias(device: str, mode: str, values: dict[str, dict[str, str]]) -> dict[str, str]:
    """Signed gate-bias source shown in the fixed-bias schematic."""
    if mode != "fixed":
        return {"label": "", "vgs_label": "", "top_sign": "", "bottom_sign": ""}
    key, symbol = ("vgg", "VGG") if device == JFET else ("vg", "VG")
    raw = (values.get(key) or {}).get("value", "")
    try:
        number = float(raw)
    except (TypeError, ValueError):
        return {"label": f"{symbol} = —", "vgs_label": "", "top_sign": "", "bottom_sign": ""}
    if device == JFET:
        vgs = -number
        top_sign, bottom_sign = ("−", "+") if number > 0 else ("", "")
    else:
        vgs = number
        if number > 0:
            top_sign, bottom_sign = "+", "−"
        elif number < 0:
            top_sign, bottom_sign = "−", "+"
        else:
            top_sign, bottom_sign = "", ""
    shown = raw.replace("-", "−")
    vgs_shown = f"{vgs:g}".replace("-", "−")
    return {
        "label": f"{symbol} = {shown} V",
        "vgs_label": f"→ VGS = {vgs_shown} V",
        "top_sign": top_sign,
        "bottom_sign": bottom_sign,
    }


def _rg_note(device: str, mode: str) -> str:
    if mode == "feedback":
        return (
            "RG: IG = 0 ในอุดมคติ ⇒ ไม่มีแรงดันตกคร่อม RG จึงได้ VG = VD; "
            "RG มีผลต่ออินพุตอิมพีแดนซ์/การโหลด AC เท่านั้น ไม่เปลี่ยน DC Q-point"
        )
    if any(field.key == "rg" for field in FIELDS[(device, mode)]):
        return (
            "RG: IG = 0 ในอุดมคติ ⇒ ไม่มีแรงดันตกคร่อม RG ใน DC; "
            "RG มีผลต่ออินพุตอิมพีแดนซ์เท่านั้น ไม่เปลี่ยน DC Q-point"
        )
    return ""


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["TEMPLATES_AUTO_RELOAD"] = True

    def render_page(device, mode, values=None, errors=None, fatal=None, op=None, bias=None, warnings=None):
        values = values or defaults(device, mode)
        chart_data = build_chart_data(op, bias) if (op is not None and bias is not None) else None
        explanation = explain(bias, op) if (op is not None and bias is not None) else []
        device_links = []
        for key in DEVICES:
            target_mode = mode if mode in DEVICE_MODES[key] else DEFAULT_MODES[key]
            device_links.append((key, DEVICE_LABELS[key], url_for("index", device=key, mode=target_mode), key == device))
        mode_links = [
            (key, MODE_LABELS[key], url_for("index", device=device, mode=key), key == mode)
            for key in DEVICE_MODES[device]
        ]
        return render_template(
            "index.html",
            device=device,
            device_label=DEVICE_LABELS[device],
            mode=mode,
            mode_label=MODE_LABELS[mode],
            device_links=device_links,
            mode_links=mode_links,
            fields=FIELDS[(device, mode)],
            units=_unit_choices(device, mode),
            values=values,
            errors=errors or {},
            fatal=fatal,
            op=op,
            rows=_result_rows(op) if op is not None else [],
            warnings=warnings or [],
            explanation=explanation,
            chart_json=json.dumps(chart_data) if chart_data else "",
            circuit_values=_circuit_values(device, mode, values),
            gate_bias=_gate_bias(device, mode, values),
            rg_note=_rg_note(device, mode),
            region_label=REGION_LABELS.get(op.region, "") if op is not None else "",
            status_label=STATUS_LABELS.get(op.region, "") if op is not None else "",
            model_label=MODEL_LABELS.get(op.model, "") if op is not None else "",
            vds_sat_expr="VGS − VT" if device == EMOSFET else "VGS − VP",
        )

    @app.get("/")
    def index():
        device = request.args.get("device", JFET)
        if device not in DEVICES:
            device = JFET
        mode = request.args.get("mode", DEFAULT_MODES[device])
        if mode not in DEVICE_MODES[device]:
            mode = DEFAULT_MODES[device]
        return render_page(device, mode)

    @app.post("/calculate")
    def calculate():
        device = request.form.get("device", JFET)
        if device not in DEVICES:
            return redirect(url_for("index"))
        mode = request.form.get("mode", DEFAULT_MODES[device])
        if mode not in DEVICE_MODES[device]:
            return redirect(url_for("index"))
        bias, errors, values = parse_form(device, mode, request.form)
        if errors or bias is None:
            return render_page(device, mode, values=values, errors=errors)

        try:
            op = solve(bias)
        except SolverError as exc:
            return render_page(device, mode, values=values, fatal={"code": exc.code, "text": exc.text})
        return render_page(device, mode, values=values, op=op, bias=bias, warnings=warnings_for(op))

    return app


def main() -> None:
    app = create_app()
    app.run(host="127.0.0.1", port=5000, debug=False)


if __name__ == "__main__":
    main()
