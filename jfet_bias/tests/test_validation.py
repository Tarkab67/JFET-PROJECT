import unittest

from jfet_bias.formatting import format_value
from jfet_bias.solver import DEVICE_MODES
from jfet_bias.validation import FIELDS, MESSAGES, defaults, parse_form


def form_for(device, mode, **overrides):
    form = {"mode": mode}
    for key, entry in defaults(device, mode).items():
        form[key] = entry["value"]
        form[f"{key}_unit"] = entry["unit"]
    form.update(overrides)
    return form


class UnitParsing(unittest.TestCase):
    def test_kilo_ohm_is_scaled(self):
        bias, errors, _values = parse_form(
            "jfet", "self", form_for("jfet", "self", rd="2.2", rd_unit="kohm"))
        self.assertEqual(errors, {})
        self.assertAlmostEqual(bias.rd, 2200.0)

    def test_milliamp_is_scaled(self):
        bias, errors, _values = parse_form(
            "jfet", "self", form_for("jfet", "self", idss="470", idss_unit="uA"))
        self.assertEqual(errors, {})
        self.assertAlmostEqual(bias.idss, 470e-6)

    def test_k_unit_microamp_per_v2_is_scaled(self):
        bias, errors, _values = parse_form(
            "emosfet", "fixed", form_for("emosfet", "fixed", k="250", k_unit="uAV2"))
        self.assertEqual(errors, {})
        self.assertAlmostEqual(bias.k, 250e-6)

    def test_k_default_is_one_mA_per_V2(self):
        bias, errors, _values = parse_form("emosfet", "fixed", form_for("emosfet", "fixed"))
        self.assertEqual(errors, {})
        self.assertAlmostEqual(bias.k, 1e-3)
        self.assertAlmostEqual(bias.vt, 2.0)

    def test_suffix_in_number_box_is_rejected(self):
        _bias, errors, values = parse_form(
            "jfet", "self", form_for("jfet", "self", rd="2.2k"))
        self.assertEqual(errors["rd"], MESSAGES["number_invalid"])
        self.assertEqual(values["rd"]["value"], "2.2k")

    def test_empty_field_is_rejected(self):
        _bias, errors, _values = parse_form(
            "jfet", "self", form_for("jfet", "self", vdd=""))
        self.assertEqual(errors["vdd"], MESSAGES["number_invalid"])

    def test_non_finite_number_is_rejected(self):
        for raw in ("nan", "inf", "-inf", "NaN"):
            _bias, errors, _values = parse_form(
                "jfet", "self", form_for("jfet", "self", rd=raw))
            self.assertEqual(errors.get("rd"), MESSAGES["number_invalid"], raw)

    def test_defaults_parse_without_errors_for_all_pairs(self):
        self.assertEqual(sum(len(v) for v in DEVICE_MODES.values()), 9)
        for device, modes in DEVICE_MODES.items():
            for mode in modes:
                bias, errors, _values = parse_form(
                    device, mode, form_for(device, mode))
                self.assertEqual(errors, {}, (device, mode))
                self.assertIsNotNone(bias, (device, mode))
                self.assertEqual(bias.device, device)
                self.assertEqual(bias.mode, mode)


class FieldSelection(unittest.TestCase):
    def test_jfet_fixed_has_vgg_not_vg(self):
        keys = {f.key for f in FIELDS[("jfet", "fixed")]}
        self.assertIn("vgg", keys)
        self.assertNotIn("vg", keys)
        self.assertNotIn("vt", keys)

    def test_mosfet_fixed_has_vg_not_vgg(self):
        for device in ("dmosfet", "emosfet"):
            keys = {f.key for f in FIELDS[(device, "fixed")]}
            self.assertIn("vg", keys)
            self.assertNotIn("vgg", keys)
            self.assertNotIn("rs", keys)

    def test_emosfet_fields_use_vt_and_k_not_idss(self):
        for mode in ("fixed", "divider", "feedback"):
            keys = {f.key for f in FIELDS[("emosfet", mode)]}
            self.assertIn("vt", keys)
            self.assertIn("k", keys)
            self.assertNotIn("idss", keys)
            self.assertNotIn("vp", keys)

    def test_feedback_has_no_source_resistor(self):
        keys = {f.key for f in FIELDS[("emosfet", "feedback")]}
        self.assertIn("rd", keys)
        self.assertIn("rg", keys)
        self.assertNotIn("rs", keys)

    def test_emosfet_self_bias_is_not_a_valid_pair(self):
        _b, errors, _v = parse_form("emosfet", "self", {"mode": "self"})
        self.assertEqual(errors.get("mode"), MESSAGES["mode_invalid"])

    def test_unknown_device_is_an_error(self):
        _b, errors, _v = parse_form("banana", "self", {})
        self.assertEqual(errors.get("device"), MESSAGES["device_invalid"])


class InputRules(unittest.TestCase):
    def test_vdd_must_be_positive(self):
        _b, errors, _v = parse_form("jfet", "self", form_for("jfet", "self", vdd="0"))
        self.assertEqual(errors["vdd"], MESSAGES["vdd_positive"])

    def test_resistance_must_be_positive(self):
        _b, errors, _v = parse_form("jfet", "self", form_for("jfet", "self", rd="-1"))
        self.assertEqual(errors["rd"], MESSAGES["rd_positive"])

    def test_idss_must_be_positive(self):
        _b, errors, _v = parse_form("jfet", "self", form_for("jfet", "self", idss="0"))
        self.assertEqual(errors["idss"], MESSAGES["idss_positive"])

    def test_vp_must_be_negative(self):
        _b, errors, _v = parse_form("jfet", "self", form_for("jfet", "self", vp="2"))
        self.assertEqual(errors["vp"], MESSAGES["vp_negative"])

    def test_vgg_must_not_be_negative(self):
        _b, errors, _v = parse_form(
            "jfet", "fixed", form_for("jfet", "fixed", vgg="-1"))
        self.assertEqual(errors["vgg"], MESSAGES["vgg_nonnegative"])

    def test_vt_must_be_positive(self):
        _b, errors, _v = parse_form(
            "emosfet", "fixed", form_for("emosfet", "fixed", vt="0"))
        self.assertEqual(errors["vt"], MESSAGES["vt_positive"])

    def test_k_must_be_positive(self):
        _b, errors, _v = parse_form(
            "emosfet", "fixed", form_for("emosfet", "fixed", k="-0.5"))
        self.assertEqual(errors["k"], MESSAGES["k_positive"])

    def test_mosfet_fixed_vg_is_signed(self):
        bias, errors, _v = parse_form(
            "emosfet", "fixed", form_for("emosfet", "fixed", vg="-1"))
        self.assertEqual(errors, {})
        self.assertAlmostEqual(bias.vg, -1.0)
        bias, errors, _v = parse_form(
            "dmosfet", "fixed", form_for("dmosfet", "fixed", vg="1.5"))
        self.assertEqual(errors, {})
        self.assertAlmostEqual(bias.vg, 1.5)
        self.assertAlmostEqual(bias.vgg, 0.0)

    def test_jfet_fixed_vgg_keeps_magnitude_semantics(self):
        bias, errors, _v = parse_form(
            "jfet", "fixed", form_for("jfet", "fixed", vgg="2"))
        self.assertEqual(errors, {})
        self.assertAlmostEqual(bias.vgg, 2.0)
        self.assertEqual(bias.device, "jfet")

    def test_unknown_mode_is_an_error(self):
        _b, errors, _v = parse_form("jfet", "nope", {})
        self.assertIn("mode", errors)


class Formatting(unittest.TestCase):
    def test_k_param_units(self):
        self.assertEqual(format_value(1e-3, "kparam"), "1 mA/V²")
        self.assertEqual(format_value(500e-6, "kparam"), "500 µA/V²")
        self.assertEqual(format_value(0.25, "kparam"), "250 mA/V²")


if __name__ == "__main__":
    unittest.main()
