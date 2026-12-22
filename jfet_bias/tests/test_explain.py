import unittest

from jfet_bias.explain import explain
from jfet_bias.solver import Bias, solve


def text_of(steps):
    return "\n".join(f"{step['title']}: {step['detail']}" for step in steps)


class ExplainFixtures(unittest.TestCase):
    def check_shape(self, steps):
        self.assertEqual(len(steps), 4)
        for step in steps:
            self.assertTrue(step["title"])
            self.assertTrue(step["detail"])

    def test_ee02_jfet_self_bias_walkthrough(self):
        bias = Bias(mode="self", vdd=15.0, rd=2e3, rs=1e3, idss=8e-3, vp=-4.0)
        steps = explain(bias, solve(bias))
        self.check_shape(steps)
        text = text_of(steps)
        self.assertIn("IDSS(1 − VGS/VP)²", text)
        self.assertIn("8 mA", text)
        self.assertIn("−ID·RS", text)
        self.assertIn("2 mA", text)
        self.assertIn("9 V", text)
        self.assertIn("saturation", text)

    def test_ee04_dmosfet_explains_positive_gate(self):
        bias = Bias(device="dmosfet", mode="fixed", vdd=15.0, rd=500.0,
                    vg=1.0, idss=8e-3, vp=-4.0)
        text = text_of(explain(bias, solve(bias)))
        self.assertIn("VGS = VG = 1 V", text)
        self.assertIn("12.5 mA", text)
        self.assertIn("VG = 1 V", text)
        self.assertIn("VD = 8.75 V", text)
        self.assertIn("saturation", text)

    def test_ee07_emosfet_uses_square_law(self):
        bias = Bias(device="emosfet", mode="fixed", vdd=15.0, rd=2e3,
                    vg=4.0, vt=2.0, k=1e-3)
        text = text_of(explain(bias, solve(bias)))
        self.assertIn("K(VGS − VT)²", text)
        self.assertIn("1 mA/V²", text)
        self.assertIn("VT = 2 V", text)
        self.assertIn("4 mA", text)
        self.assertIn("VDS(sat) = VGS − VT = 2 V", text)
        self.assertIn("VGS = VG = 4 V", text)

    def test_ee08_divider_shows_vg_and_rs(self):
        bias = Bias(device="emosfet", mode="divider", vdd=15.0, rd=2e3, rs=500.0,
                    r1=200e3, r2=100e3, vt=2.0, k=0.5e-3)
        text = text_of(explain(bias, solve(bias)))
        self.assertIn("VG = VDD·R2/(R1 + R2)", text)
        self.assertIn("5 V", text)
        self.assertIn("2 mA", text)
        self.assertIn("VS = 1 V", text)
        self.assertIn("VD = 11 V", text)

    def test_ee09_feedback_shows_ig_zero_and_rg_role(self):
        bias = Bias(device="emosfet", mode="feedback", vdd=12.0, rd=2e3,
                    vt=2.0, k=1e-3)
        text = text_of(explain(bias, solve(bias)))
        self.assertIn("IG = 0", text)
        self.assertIn("RG", text)
        self.assertIn("VDD − ID·RD", text)
        self.assertIn("4 mA", text)
        self.assertIn("VG = 4 V", text)
        self.assertIn("VD = 4 V", text)

    def test_emosfet_cutoff_explanation(self):
        bias = Bias(device="emosfet", mode="fixed", vdd=15.0, rd=2e3,
                    vg=1.0, vt=2.0, k=1e-3)
        text = text_of(explain(bias, solve(bias)))
        self.assertIn("Cutoff", text)
        self.assertIn("VT = 2 V", text)
        self.assertIn("ID = 0", text)
        self.assertIn("≤ VT", text)

    def test_jfet_ohmic_explanation_mentions_triode_formula(self):
        bias = Bias(mode="self", vdd=6.0, rd=2e3, rs=1e3, idss=8e-3, vp=-4.0)
        text = text_of(explain(bias, solve(bias)))
        self.assertIn("k[2(VGS − VP)·VDS − VDS²]", text)
        self.assertIn("ohmic", text)
        self.assertIn("Shockley", text)


if __name__ == "__main__":
    unittest.main()
