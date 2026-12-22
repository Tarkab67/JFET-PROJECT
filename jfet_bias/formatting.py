"""Number formatting for the UI (3 significant figures, engineering units)."""

from __future__ import annotations

KINDS = ("voltage", "current", "resistance", "power", "gm", "kparam")

_UNITS = {
    "voltage": ((1.0, "V"), (1e-3, "mV")),
    "current": ((1.0, "A"), (1e-3, "mA"), (1e-6, "µA")),
    "resistance": ((1e6, "MΩ"), (1e3, "kΩ"), (1.0, "Ω")),
    "power": ((1.0, "W"), (1e-3, "mW"), (1e-6, "µW")),
    "gm": ((1.0, "A/V"), (1e-3, "mA/V")),
    "kparam": ((1e-3, "mA/V²"), (1e-6, "µA/V²"), (1.0, "A/V²")),
}


def _sig(value: float, digits: int = 3) -> str:
    text = f"{value:.{digits}g}"
    if "e" in text or "E" in text:
        text = f"{value:.{max(digits - 1, 0)}f}".rstrip("0").rstrip(".")
    return text


def format_value(value: float, kind: str) -> str:
    """Format ``value`` (SI) in the friendliest unit of ``kind``."""
    if kind not in _UNITS:
        raise ValueError(f"unknown kind: {kind}")
    if value == 0:
        factor, suffix = _UNITS[kind][0]
        return f"0 {suffix}"
    magnitude = abs(value)
    for factor, suffix in _UNITS[kind]:
        scaled = magnitude / factor
        if scaled >= 1.0:
            return f"{_sig(value / factor)} {suffix}"
    factor, suffix = _UNITS[kind][-1]
    return f"{_sig(value / factor)} {suffix}"


def format_plain(value: float, digits: int = 3) -> str:
    return _sig(value, digits)
