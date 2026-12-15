import unittest

from jfet_bias.validation import MESSAGES, defaults, parse_form


def form_for(mode, **overrides):
    form = {"mode": mode}
    for key, entry in defaults(mode).items():
        form[key] = entry["value"]
        form[f"{key}_unit"] = entry["unit"]
    form.update(overrides)
    return form


class UnitParsing(unittest.TestCase):
    def test_kilo_ohm_is_scaled(self):
        bias, errors, _values = parse_form("self", form_for("self", rd="2.2", rd_unit="kohm"))
        self.assertEqual(errors, {})
        self.assertAlmostEqual(bias.rd, 2200.0)

    def test_milliamp_is_scaled(self):
        bias, errors, _values = parse_form("self", form_for("self", idss="470", idss_unit="uA"))
        self.assertEqual(errors, {})
        self.assertAlmostEqual(bias.idss, 470e-6)

    def test_suffix_in_number_box_is_rejected(self):
        _bias, errors, values = parse_form("self", form_for("self", rd="2.2k"))
        self.assertEqual(errors["rd"], MESSAGES["number_invalid"])
        self.assertEqual(values["rd"]["value"], "2.2k")

    def test_empty_field_is_rejected(self):
        _bias, errors, _values = parse_form("self", form_for("self", vdd=""))
        self.assertEqual(errors["vdd"], MESSAGES["number_invalid"])

    def test_defaults_parse_without_errors(self):
        for mode in ("self", "divider", "fixed"):
            bias, errors, _values = parse_form(mode, form_for(mode))
            self.assertEqual(errors, {}, mode)
            self.assertIsNotNone(bias, mode)
            self.assertGreater(bias.idss, 0)
            self.assertLess(bias.vp, 0)


class InputRules(unittest.TestCase):
    def test_vdd_must_be_positive(self):
        _b, errors, _v = parse_form("self", form_for("self", vdd="0"))
        self.assertEqual(errors["vdd"], MESSAGES["vdd_positive"])

    def test_resistance_must_be_positive(self):
        _b, errors, _v = parse_form("self", form_for("self", rd="-1"))
        self.assertEqual(errors["rd"], MESSAGES["rd_positive"])

    def test_idss_must_be_positive(self):
        _b, errors, _v = parse_form("self", form_for("self", idss="0"))
        self.assertEqual(errors["idss"], MESSAGES["idss_positive"])

    def test_vp_must_be_negative(self):
        _b, errors, _v = parse_form("self", form_for("self", vp="2"))
        self.assertEqual(errors["vp"], MESSAGES["vp_negative"])

    def test_vgg_must_not_be_negative(self):
        _b, errors, _v = parse_form("fixed", form_for("fixed", vgg="-1"))
        self.assertEqual(errors["vgg"], MESSAGES["vgg_nonnegative"])

    def test_unknown_mode_is_an_error(self):
        _b, errors, _v = parse_form("nope", {})
        self.assertIn("mode", errors)


if __name__ == "__main__":
    unittest.main()
