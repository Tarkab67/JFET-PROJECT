import unittest

from jfet_bias.app import create_app
from jfet_bias.validation import MESSAGES, defaults


def form_for(device, mode, **overrides):
    form = {"device": device, "mode": mode}
    for key, entry in defaults(device, mode).items():
        form[key] = entry["value"]
        form[f"{key}_unit"] = entry["unit"]
    form.update(overrides)
    return form


EE_CASES = [
    (
        "ee01", "jfet", "fixed",
        dict(vdd="15", rd="2", rd_unit="kohm", vgg="2",
             idss="8", idss_unit="mA", vp="-4"),
        ["2 mA", "-2 V", "11 V", "VDS(sat) = VGS − VP", "โซนอิ่มตัว"],
    ),
    (
        "ee02", "jfet", "self",
        dict(vdd="15", rd="2", rd_unit="kohm", rs="1", rs_unit="kohm",
             idss="8", idss_unit="mA", vp="-4"),
        ["2 mA", "-2 V", "9 V", "Shockley"],
    ),
    (
        "ee03", "jfet", "divider",
        dict(vdd="15", rd="1", rd_unit="kohm", rs="1", rs_unit="kohm",
             r1="400", r1_unit="kohm", r2="100", r2_unit="kohm",
             idss="8", idss_unit="mA", vp="-4"),
        ["4.13 mA", "-1.13 V", "6.75 V", "<th>VG</th><td>3 V</td>", "โซนอิ่มตัว"],
    ),
    (
        "ee04", "dmosfet", "fixed",
        dict(vdd="15", rd="0.5", rd_unit="kohm", vg="1",
             idss="8", idss_unit="mA", vp="-4"),
        ["12.5 mA", "1 V", "8.75 V", "d-MOSFET", "enhancement"],
    ),
    (
        "ee05", "dmosfet", "self",
        dict(vdd="15", rd="2", rd_unit="kohm", rs="1", rs_unit="kohm",
             idss="8", idss_unit="mA", vp="-4"),
        ["2 mA", "-2 V", "9 V", "d-MOSFET"],
    ),
    (
        "ee06", "dmosfet", "divider",
        dict(vdd="15", rd="0.5", rd_unit="kohm", rs="0.2", rs_unit="kohm",
             r1="400", r1_unit="kohm", r2="100", r2_unit="kohm",
             idss="8", idss_unit="mA", vp="-4"),
        ["11.3 mA", "747 mV", "7.11 V", "<th>VG</th><td>3 V</td>", "enhancement"],
    ),
    (
        "ee07", "emosfet", "fixed",
        dict(vdd="15", rd="2", rd_unit="kohm", vg="4", vt="2",
             k="1", k_unit="mAV2"),
        ["4 mA", "7 V", "VDS(sat) = VGS − VT", "Square-law (saturation)",
         "e-MOSFET"],
    ),
    (
        "ee08", "emosfet", "divider",
        dict(vdd="15", rd="2", rd_unit="kohm", rs="0.5", rs_unit="kohm",
             r1="200", r1_unit="kohm", r2="100", r2_unit="kohm",
             vt="2", k="0.5", k_unit="mAV2"),
        ["<th>ID</th><td>2 mA</td>", "<th>VGS</th><td>4 V</td>",
         "<th>VDS</th><td>10 V</td>", "<th>VG</th><td>5 V</td>",
         "VDS(sat) = VGS − VT"],
    ),
    (
        "ee09", "emosfet", "feedback",
        dict(vdd="12", rd="2", rd_unit="kohm", vt="2",
             k="1", k_unit="mAV2", rg="1", rg_unit="Mohm"),
        ["4 mA", "<th>VG</th><td>4 V</td>", "<th>VD</th><td>4 V</td>",
         "<th>VDS</th><td>4 V</td>", "IG = 0", "Drain-feedback bias"],
    ),
]


class IndexPage(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_index_renders(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("<title>FET Bias &amp; Q-Point Analyzer</title>", html)
        self.assertIn('data-symbol="jfet"', html)

    def test_mode_query_switches_fields(self):
        html = self.client.get("/?mode=fixed").get_data(as_text=True)
        self.assertIn('name="vgg"', html)
        self.assertNotIn('name="rs"', html)
        self.assertIn("Fixed bias", html)

    def test_unknown_mode_falls_back_to_self(self):
        response = self.client.get("/?mode=banana")
        self.assertEqual(response.status_code, 200)
        self.assertIn('name="rs"', response.get_data(as_text=True))

    def test_dmosfet_defaults_to_fixed_with_signed_vg(self):
        html = self.client.get("/?device=dmosfet").get_data(as_text=True)
        self.assertIn('name="vg"', html)
        self.assertIn('name="vg_unit"', html)
        self.assertNotIn('name="vgg"', html)
        self.assertNotIn('name="rs"', html)
        self.assertIn("d-MOSFET", html)
        self.assertIn('data-symbol="dmosfet"', html)

    def test_dmosfet_self_uses_same_fields_as_jfet(self):
        html = self.client.get("/?device=dmosfet&mode=self").get_data(as_text=True)
        self.assertIn('name="rs"', html)
        self.assertIn('name="idss"', html)
        self.assertNotIn('name="vt"', html)
        self.assertIn("Self-bias", html)

    def test_emosfet_feedback_fields_and_symbol(self):
        html = self.client.get("/?device=emosfet&mode=feedback").get_data(as_text=True)
        for key in ("vdd", "rd", "rg", "vt", "k"):
            self.assertIn(f'name="{key}"', html)
        for key in ("idss", "vp", "rs", "vgg", "vg"):
            self.assertNotIn(f'name="{key}"', html)
        self.assertIn("Drain-feedback bias", html)
        self.assertIn('data-symbol="emosfet"', html)
        self.assertIn("IG = 0", html)
        self.assertNotIn("Self-bias", html)

    def test_emosfet_offers_k_unit_selector(self):
        html = self.client.get("/?device=emosfet&mode=fixed").get_data(as_text=True)
        self.assertIn('name="k_unit"', html)
        self.assertIn("mA/V²", html)
        self.assertIn("VT", html)
        self.assertNotIn('name="idss"', html)

    def test_invalid_mode_for_device_falls_back_to_device_default(self):
        html = self.client.get("/?device=emosfet&mode=self").get_data(as_text=True)
        self.assertIn('name="vt"', html)
        self.assertIn('name="vg"', html)
        self.assertNotIn('name="rs"', html)

    def test_unknown_device_falls_back_to_jfet_self(self):
        html = self.client.get("/?device=banana").get_data(as_text=True)
        self.assertIn('name="idss"', html)
        self.assertIn('name="rs"', html)

    def test_device_links_respect_supported_modes(self):
        html = self.client.get("/?device=emosfet&mode=feedback").get_data(as_text=True)
        self.assertIn('href="/?device=jfet&amp;mode=self"', html)
        self.assertIn('href="/?device=dmosfet&amp;mode=fixed"', html)
        html = self.client.get("/?device=jfet&mode=divider").get_data(as_text=True)
        self.assertIn('href="/?device=dmosfet&amp;mode=divider"', html)
        self.assertIn('href="/?device=emosfet&amp;mode=divider"', html)

    def test_divider_fields(self):
        html = self.client.get("/?mode=divider").get_data(as_text=True)
        for key in ("r1", "r2", "rd", "rs"):
            self.assertIn(f'name="{key}"', html)


class CalculatePage(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_valid_submit_shows_numbers(self):
        html = self.client.post(
            "/calculate", data=form_for("jfet", "self")).get_data(as_text=True)
        self.assertIn("1.07 mA", html)
        self.assertIn('<table class="results">', html)
        self.assertIn("transferChart", html)
        self.assertIn("สมการอุปกรณ์", html)

    def test_invalid_submit_hides_results(self):
        html = self.client.post(
            "/calculate", data=form_for("jfet", "self", rd="0")).get_data(as_text=True)
        self.assertIn(MESSAGES["rd_positive"], html)
        self.assertNotIn('<table class="results">', html)
        self.assertNotIn("transferChart", html)

    def test_suffix_in_number_box_is_reported(self):
        html = self.client.post(
            "/calculate", data=form_for("jfet", "self", rs="1k")).get_data(as_text=True)
        self.assertIn(MESSAGES["number_invalid"], html)
        self.assertIn('value="1k"', html)

    def test_triode_case_shows_warning(self):
        html = self.client.post(
            "/calculate",
            data=form_for("jfet", "self", rd="20", rd_unit="kohm"),
        ).get_data(as_text=True)
        self.assertIn("โซน ohmic", html)
        self.assertIn('<table class="results">', html)

    def test_gate_forward_shows_fatal_banner(self):
        html = self.client.post(
            "/calculate",
            data=form_for("jfet", "divider", r1="10", r1_unit="kohm",
                          r2="90", r2_unit="kohm"),
        ).get_data(as_text=True)
        self.assertIn("ERROR", html)
        self.assertIn("VGS", html)
        self.assertNotIn('<table class="results">', html)
        self.assertNotIn("transferChart", html)

    def test_fixed_mode_keeps_fixed_fields(self):
        html = self.client.post(
            "/calculate", data=form_for("jfet", "fixed")).get_data(as_text=True)
        self.assertIn('name="vgg"', html)
        self.assertIn("1.25 mA", html)

    def test_emosfet_cutoff_reports_zero_current_and_keeps_charts(self):
        html = self.client.post(
            "/calculate",
            data=form_for("emosfet", "fixed", vg="1"),
        ).get_data(as_text=True)
        self.assertIn("Cutoff — ID = 0", html)
        self.assertIn("<th>ID</th><td>0 A</td>", html)
        self.assertIn("<th>VDS</th><td>15 V</td>", html)
        self.assertIn("VT", html)
        self.assertIn('<table class="results">', html)
        self.assertIn("transferChart", html)

    def test_emosfet_ohmic_warning_uses_threshold_notation(self):
        html = self.client.post(
            "/calculate",
            data=form_for("emosfet", "fixed", vdd="5", rd="10", rd_unit="kohm",
                          vg="4"),
        ).get_data(as_text=True)
        self.assertIn("โซน ohmic", html)
        self.assertIn("VGS − VT", html)
        self.assertIn("2·K·VDS", html)

    def test_unknown_device_on_post_redirects(self):
        response = self.client.post(
            "/calculate", data={"device": "banana", "mode": "self"})
        self.assertEqual(response.status_code, 302)

    def test_unsupported_pair_on_post_redirects(self):
        data = form_for("emosfet", "fixed")
        data["mode"] = "self"
        response = self.client.post("/calculate", data=data)
        self.assertEqual(response.status_code, 302)


class AssignmentCasesThroughUi(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_all_nine_cases(self):
        for name, device, mode, overrides, expected in EE_CASES:
            with self.subTest(case=name):
                data = form_for(device, mode, **overrides)
                response = self.client.post("/calculate", data=data)
                self.assertEqual(response.status_code, 200)
                html = response.get_data(as_text=True)
                self.assertNotIn("ERROR —", html)
                for fragment in expected:
                    self.assertIn(fragment, html, (name, fragment))
                self.assertIn("<table class=\"results\">", html)
                self.assertIn("transferChart", html)

    def test_feedback_shows_rg_note(self):
        data = form_for("emosfet", "feedback", vdd="12", rd="2", rd_unit="kohm",
                        vt="2", k="1", k_unit="mAV2", rg="1", rg_unit="Mohm")
        html = self.client.post("/calculate", data=data).get_data(as_text=True)
        self.assertIn("ไม่มีแรงดันตกคร่อม RG", html)
        self.assertIn("VG = VD", html)
        self.assertIn("VDD − ID·RD", html)

    def test_default_emosfet_pages_work_without_overrides(self):
        for mode in ("fixed", "divider", "feedback"):
            with self.subTest(mode=mode):
                html = self.client.post(
                    "/calculate", data=form_for("emosfet", mode)).get_data(as_text=True)
                self.assertIn('<table class="results">', html, mode)
                self.assertNotIn("ERROR —", html)


if __name__ == "__main__":
    unittest.main()
