import unittest

from jfet_bias.app import create_app
from jfet_bias.validation import MESSAGES, defaults


def form_for(mode, **overrides):
    form = {"mode": mode}
    for key, entry in defaults(mode).items():
        form[key] = entry["value"]
        form[f"{key}_unit"] = entry["unit"]
    form.update(overrides)
    return form


class IndexPage(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_index_renders(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("<title>JFET Bias Calculator</title>", response.get_data(as_text=True))

    def test_mode_query_switches_fields(self):
        html = self.client.get("/?mode=fixed").get_data(as_text=True)
        self.assertIn('name="vgg"', html)
        self.assertNotIn('name="rs"', html)
        self.assertIn("Fixed bias", html)

    def test_unknown_mode_falls_back_to_self(self):
        response = self.client.get("/?mode=banana")
        self.assertEqual(response.status_code, 200)
        self.assertIn('name="rs"', response.get_data(as_text=True))


class CalculatePage(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_valid_submit_shows_numbers(self):
        html = self.client.post("/calculate", data=form_for("self")).get_data(as_text=True)
        self.assertIn("1.07 mA", html)
        self.assertIn('<table class="results">', html)
        self.assertIn("transferChart", html)

    def test_invalid_submit_hides_results(self):
        html = self.client.post("/calculate", data=form_for("self", rd="0")).get_data(as_text=True)
        self.assertIn(MESSAGES["rd_positive"], html)
        self.assertNotIn('<table class="results">', html)
        self.assertNotIn("transferChart", html)

    def test_suffix_in_number_box_is_reported(self):
        html = self.client.post("/calculate", data=form_for("self", rs="1k")).get_data(as_text=True)
        self.assertIn(MESSAGES["number_invalid"], html)
        self.assertIn('value="1k"', html)

    def test_triode_case_shows_warning(self):
        html = self.client.post(
            "/calculate",
            data=form_for("self", rd="20", rd_unit="kohm"),
        ).get_data(as_text=True)
        self.assertIn("โซน ohmic", html)
        self.assertIn('<table class="results">', html)

    def test_gate_forward_shows_fatal_banner(self):
        html = self.client.post(
            "/calculate",
            data=form_for("divider", r1="10", r1_unit="kohm", r2="90", r2_unit="kohm"),
        ).get_data(as_text=True)
        self.assertIn("ERROR", html)
        self.assertIn("VGS", html)
        self.assertNotIn('<table class="results">', html)

    def test_fixed_mode_keeps_fixed_fields(self):
        html = self.client.post("/calculate", data=form_for("fixed")).get_data(as_text=True)
        self.assertIn('name="vgg"', html)
        self.assertIn("1.25 mA", html)


if __name__ == "__main__":
    unittest.main()
