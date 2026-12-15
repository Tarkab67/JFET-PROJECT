import unittest

from jfet_bias.formatting import format_value
from jfet_bias.regions import warnings_for
from jfet_bias.solver import Bias, solve, SolverError


def codes(notes):
    return [note["code"] for note in notes]


class SaturationRegion(unittest.TestCase):
    def test_default_saturation_has_no_warnings(self):
        op = solve(Bias(mode="self", vdd=15.0, rd=1500.0, rs=1000.0,
                        idss=5e-3, vp=-2.0))
        self.assertEqual(warnings_for(op), [])


class OhmicRegion(unittest.TestCase):
    def test_ohmic_warning_names_both_voltages(self):
        op = solve(Bias(mode="self", vdd=15.0, rd=20e3, rs=1000.0,
                        idss=5e-3, vp=-2.0))
        notes = warnings_for(op)
        self.assertIn("ohmic", codes(notes))
        text = notes[0]["text"]
        self.assertIn(format_value(op.vds, "voltage"), text)
        self.assertIn(format_value(op.vds_sat, "voltage"), text)
        self.assertEqual(notes[0]["level"], "warning")


class CutoffRegion(unittest.TestCase):
    def test_cutoff_warning_mentions_vgs_off(self):
        op = solve(Bias(mode="fixed", vdd=15.0, rd=1500.0, vgg=2.0,
                        idss=5e-3, vp=-2.0))
        notes = warnings_for(op)
        self.assertIn("cutoff", codes(notes))
        self.assertIn("VGS(off)", notes[0]["text"])


class NonPositiveVds(unittest.TestCase):
    def test_negative_vds_is_flagged(self):
        from dataclasses import replace

        op = solve(Bias(mode="self", vdd=15.0, rd=1500.0, rs=1000.0,
                        idss=5e-3, vp=-2.0))
        notes = warnings_for(replace(op, vds=-0.2, vd=op.vs - 0.2))
        self.assertIn("vds_nonpositive", codes(notes))


class GateForward(unittest.TestCase):
    def test_gate_forward_never_returns_numbers(self):
        with self.assertRaises(SolverError):
            solve(Bias(mode="divider", vdd=15.0, rd=1500.0, rs=1000.0,
                       r1=10e3, r2=90e3, idss=5e-3, vp=-2.0))


if __name__ == "__main__":
    unittest.main()
