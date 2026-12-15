"""Flask entry point for the JFET bias calculator."""

from __future__ import annotations

import json

from flask import Flask, redirect, render_template, request, url_for

from .charts import build_chart_data
from .formatting import format_value
from .regions import warnings_for
from .solver import MODE_LABELS, MODES, Bias, SolverError, solve
from .validation import FIELDS, defaults, parse_form, units_for

UNIT_LABELS = {
    "V": "V", "uA": "µA", "mA": "mA", "A": "A",
    "ohm": "Ω", "kohm": "kΩ", "Mohm": "MΩ",
}
REGION_LABELS = {
    "saturation": "โซนอิ่มตัว (saturation)",
    "ohmic": "โซน ohmic (triode)",
    "cutoff": "cutoff",
}
MODEL_LABELS = {
    "shockley": "Shockley (saturation)",
    "triode": "triode (ohmic)",
    "cutoff": "cutoff",
}


def _unit_choices(mode: str) -> dict[str, list[tuple[str, str]]]:
    return {
        field.key: [(code, label) for code, label, _factor in units_for(field.kind)]
        for field in FIELDS[mode]
    }


def _circuit_values(mode: str, values: dict[str, dict[str, str]]) -> dict[str, str]:
    out = {}
    for field in FIELDS[mode]:
        entry = values.get(field.key, {})
        raw = entry.get("value") or "—"
        unit = UNIT_LABELS.get(entry.get("unit", ""), entry.get("unit", ""))
        out[field.key] = f"{raw} {unit}".strip()
    return out


def _result_rows(op) -> list[tuple[str, str, str]]:
    return [
        ("ID", format_value(op.id, "current"), "กระแสเดรน"),
        ("VGS", format_value(op.vgs, "voltage"), "แรงดันเกต–ซอร์ส"),
        ("VDS", format_value(op.vds, "voltage"), "แรงดันเดรน–ซอร์ส"),
        ("VG", format_value(op.vg, "voltage"), "แรงดันเกต"),
        ("VD", format_value(op.vd, "voltage"), "แรงดันเดรน"),
        ("VS", format_value(op.vs, "voltage"), "แรงดันซอร์ส"),
        ("VDS(sat) = VGS − VP", format_value(op.vds_sat, "voltage"), "ขอบโซนอิ่มตัว"),
        ("gm", format_value(op.gm, "gm"), "ความชัน small-signal"),
        ("P_D = ID·VDS", format_value(op.pd, "power"), "กำลังสูญเสียที่ JFET"),
    ]


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["TEMPLATES_AUTO_RELOAD"] = True

    def render_page(mode, values=None, errors=None, fatal=None, op=None, bias=None, warnings=None):
        values = values or defaults(mode)
        chart_data = build_chart_data(op, bias) if (op is not None and bias is not None) else None
        return render_template(
            "index.html",
            mode=mode,
            mode_label=MODE_LABELS[mode],
            modes=[(m, MODE_LABELS[m]) for m in MODES],
            fields=FIELDS[mode],
            units=_unit_choices(mode),
            values=values,
            errors=errors or {},
            fatal=fatal,
            op=op,
            rows=_result_rows(op) if op is not None else [],
            warnings=warnings or [],
            chart_json=json.dumps(chart_data) if chart_data else "",
            circuit_values=_circuit_values(mode, values),
            region_label=REGION_LABELS.get(op.region, "") if op is not None else "",
            model_label=MODEL_LABELS.get(op.model, "") if op is not None else "",
        )

    @app.get("/")
    def index():
        mode = request.args.get("mode", "self")
        if mode not in MODES:
            mode = "self"
        return render_page(mode)

    @app.post("/calculate")
    def calculate():
        mode = request.form.get("mode", "self")
        if mode not in MODES:
            return redirect(url_for("index"))
        bias, errors, values = parse_form(mode, request.form)
        if errors or bias is None:
            return render_page(mode, values=values, errors=errors)

        try:
            op = solve(bias)
        except SolverError as exc:
            return render_page(mode, values=values, fatal={"code": exc.code, "text": exc.text})
        return render_page(mode, values=values, op=op, bias=bias, warnings=warnings_for(op))

    return app


def main() -> None:
    app = create_app()
    app.run(host="127.0.0.1", port=5000, debug=False)


if __name__ == "__main__":
    main()
