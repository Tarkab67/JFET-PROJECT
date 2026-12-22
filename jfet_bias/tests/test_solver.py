import unittest

from jfet_bias.solver import (
    CUTOFF,
    OHMIC,
    SATURATION,
    Bias,
    SolverError,
    solve,
)


class SaturationFixtures(unittest.TestCase):
    def test_self_bias_defaults(self):
        op = solve(Bias(mode="self", vdd=15.0, rd=1500.0, rs=1000.0,
                        idss=5e-3, vp=-2.0))
        self.assertEqual(op.region, SATURATION)
        self.assertAlmostEqual(op.id * 1000, 1.0734, places=3)
        self.assertAlmostEqual(op.vgs, -1.0734, places=3)
        self.assertAlmostEqual(op.vds, 12.3166, places=3)

    def test_divider_defaults(self):
        op = solve(Bias(mode="divider", vdd=15.0, rd=1500.0, rs=1000.0,
                        r1=200e3, r2=18e3, idss=5e-3, vp=-2.0))
        self.assertEqual(op.region, SATURATION)
        self.assertAlmostEqual(op.vg, 1.2385, places=3)
        self.assertAlmostEqual(op.id * 1000, 1.98, places=3)
        self.assertAlmostEqual(op.vgs, -0.7414, places=3)
        self.assertAlmostEqual(op.vds, 10.0501, places=3)

    def test_fixed_bias_defaults(self):
        op = solve(Bias(mode="fixed", vdd=15.0, rd=1500.0, vgg=1.0,
                        idss=5e-3, vp=-2.0))
        self.assertEqual(op.region, SATURATION)
        self.assertAlmostEqual(op.id * 1000, 1.25, places=3)
        self.assertAlmostEqual(op.vgs, -1.0, places=3)
        self.assertAlmostEqual(op.vds, 13.125, places=3)

    def test_gm_saturation_formula(self):
        op = solve(Bias(mode="fixed", vdd=15.0, rd=1500.0, vgg=1.0,
                        idss=5e-3, vp=-2.0))
        self.assertAlmostEqual(op.gm * 1000, 2.5, places=3)

    def test_power_and_nodes(self):
        op = solve(Bias(mode="self", vdd=15.0, rd=1500.0, rs=1000.0,
                        idss=5e-3, vp=-2.0))
        self.assertAlmostEqual(op.pd, op.id * op.vds)
        self.assertAlmostEqual(op.vd, op.vdd - op.id * op.rd)
        self.assertAlmostEqual(op.vs, op.id * op.rs)
        self.assertAlmostEqual(op.vds, op.vd - op.vs)


class TriodeFixtures(unittest.TestCase):
    def test_self_bias_large_rd_is_ohmic(self):
        op = solve(Bias(mode="self", vdd=15.0, rd=20e3, rs=1000.0,
                        idss=5e-3, vp=-2.0))
        self.assertEqual(op.region, OHMIC)
        self.assertEqual(op.model, "triode")
        self.assertAlmostEqual(op.id * 1000, 0.702917, places=4)
        self.assertAlmostEqual(op.vgs, -0.702917, places=4)
        self.assertAlmostEqual(op.vds, 0.238740, places=4)
        self.assertLessEqual(op.vds, op.vds_sat + 1e-9)

    def test_fixed_bias_large_rd_is_ohmic(self):
        op = solve(Bias(mode="fixed", vdd=15.0, rd=20e3, vgg=1.0,
                        idss=5e-3, vp=-2.0))
        self.assertEqual(op.region, OHMIC)
        self.assertAlmostEqual(op.id * 1000, 0.732181, places=4)
        self.assertAlmostEqual(op.vds, 0.356374, places=4)

    def test_divider_is_ohmic(self):
        op = solve(Bias(mode="divider", vdd=5.7, rd=4.69e3, rs=4.57e3,
                        r1=187.4e3, r2=125e3, idss=5e-3, vp=-2.0))
        self.assertEqual(op.region, OHMIC)
        self.assertAlmostEqual(op.vg, 2.2807, places=3)
        self.assertAlmostEqual(op.id * 1000, 0.597939, places=4)
        self.assertAlmostEqual(op.vgs, -0.451853, places=4)
        self.assertAlmostEqual(op.vds, 0.163081, places=4)

    def test_ohmic_gm_uses_triode_form(self):
        op = solve(Bias(mode="fixed", vdd=15.0, rd=20e3, vgg=1.0,
                        idss=5e-3, vp=-2.0))
        k = 5e-3 / 4.0
        self.assertAlmostEqual(op.gm, 2 * k * op.vds, places=9)


class ErrorCases(unittest.TestCase):
    def test_fixed_bias_cutoff(self):
        op = solve(Bias(mode="fixed", vdd=15.0, rd=1500.0, vgg=2.0,
                        idss=5e-3, vp=-2.0))
        self.assertEqual(op.region, CUTOFF)
        self.assertAlmostEqual(op.id, 0.0)
        self.assertAlmostEqual(op.vds, 15.0)

    def test_gate_forward_is_solver_error(self):
        with self.assertRaises(SolverError) as ctx:
            solve(Bias(mode="divider", vdd=15.0, rd=1500.0, rs=1000.0,
                       r1=10e3, r2=90e3, idss=5e-3, vp=-2.0))
        self.assertEqual(ctx.exception.code, "gate_forward")

    def test_no_operating_point_is_solver_error(self):
        from unittest import mock
        import jfet_bias.solver as solver

        bias = Bias(mode="self", vdd=15.0, rd=1500.0, rs=1000.0,
                    idss=5e-3, vp=-2.0)
        with mock.patch.object(solver, "_roots", return_value=[]):
            with self.assertRaises(SolverError) as ctx:
                solver.solve(bias)
        self.assertEqual(ctx.exception.code, "no_operating_point")


class MosfetFixtures(unittest.TestCase):
    """EE01 and EE04-EE09 golden values from the Lab 06 brief."""

    def test_ee01_jfet_fixed(self):
        op = solve(Bias(mode="fixed", vdd=15.0, rd=2e3, vgg=2.0,
                        idss=8e-3, vp=-4.0))
        self.assertEqual(op.region, SATURATION)
        self.assertAlmostEqual(op.id * 1000, 2.0, places=6)
        self.assertAlmostEqual(op.vgs, -2.0, places=6)
        self.assertAlmostEqual(op.vds, 11.0, places=6)
        self.assertAlmostEqual(op.vds_sat, 2.0, places=6)
        self.assertAlmostEqual(op.vd, 11.0, places=6)
        self.assertAlmostEqual(op.gm * 1000, 2.0, places=6)
        self.assertEqual(op.model, "shockley")

    def test_ee04_dmosfet_fixed_positive_vgs(self):
        op = solve(Bias(device="dmosfet", mode="fixed", vdd=15.0, rd=500.0,
                        vg=1.0, idss=8e-3, vp=-4.0))
        self.assertEqual(op.region, SATURATION)
        self.assertEqual(op.model, "shockley")
        self.assertAlmostEqual(op.id * 1000, 12.5, places=6)
        self.assertGreater(op.id, 8e-3)  # ID > IDSS is allowed for d-MOSFET
        self.assertAlmostEqual(op.vgs, 1.0, places=6)
        self.assertAlmostEqual(op.vds, 8.75, places=6)
        self.assertAlmostEqual(op.vds_sat, 5.0, places=6)
        self.assertAlmostEqual(op.vg, 1.0, places=6)
        self.assertAlmostEqual(op.vd, 8.75, places=6)
        self.assertAlmostEqual(op.gm * 1000, 5.0, places=6)

    def test_ee05_dmosfet_self(self):
        op = solve(Bias(device="dmosfet", mode="self", vdd=15.0, rd=2e3,
                        rs=1e3, idss=8e-3, vp=-4.0))
        self.assertEqual(op.region, SATURATION)
        self.assertAlmostEqual(op.id * 1000, 2.0, places=6)
        self.assertAlmostEqual(op.vgs, -2.0, places=6)
        self.assertAlmostEqual(op.vds, 9.0, places=6)
        self.assertAlmostEqual(op.vs, 2.0, places=6)
        self.assertAlmostEqual(op.vd, 11.0, places=6)

    def test_ee06_dmosfet_divider(self):
        op = solve(Bias(device="dmosfet", mode="divider", vdd=15.0, rd=500.0,
                        rs=200.0, r1=400e3, r2=100e3, idss=8e-3, vp=-4.0))
        self.assertEqual(op.region, SATURATION)
        self.assertAlmostEqual(op.vg, 3.0, places=9)
        self.assertAlmostEqual(op.id * 1000, 11.266028, places=4)
        self.assertAlmostEqual(op.vgs, 0.746794, places=4)
        self.assertGreater(op.vgs, 0.0)
        self.assertAlmostEqual(op.vs, 2.253206, places=4)
        self.assertAlmostEqual(op.vd, 9.366986, places=4)
        self.assertAlmostEqual(op.vds, 7.113780, places=4)
        self.assertAlmostEqual(op.vds_sat, 4.746794, places=4)

    def test_ee07_emosfet_fixed(self):
        op = solve(Bias(device="emosfet", mode="fixed", vdd=15.0, rd=2e3,
                        vg=4.0, vt=2.0, k=1e-3))
        self.assertEqual(op.region, SATURATION)
        self.assertEqual(op.model, "square_law")
        self.assertAlmostEqual(op.id * 1000, 4.0, places=6)
        self.assertAlmostEqual(op.vgs, 4.0, places=6)
        self.assertAlmostEqual(op.vds, 7.0, places=6)
        self.assertAlmostEqual(op.vds_sat, 2.0, places=6)
        self.assertAlmostEqual(op.gm * 1000, 4.0, places=6)
        self.assertAlmostEqual(op.pd, 28e-3, places=9)
        self.assertAlmostEqual(op.vds, op.vd, places=9)

    def test_ee07_below_threshold_is_cutoff(self):
        op = solve(Bias(device="emosfet", mode="fixed", vdd=15.0, rd=2e3,
                        vg=1.0, vt=2.0, k=1e-3))
        self.assertEqual(op.region, CUTOFF)
        self.assertEqual(op.model, "cutoff")
        self.assertAlmostEqual(op.id, 0.0)
        self.assertAlmostEqual(op.vgs, 1.0, places=6)
        self.assertAlmostEqual(op.vds, 15.0, places=6)
        self.assertAlmostEqual(op.vd, 15.0, places=6)
        self.assertAlmostEqual(op.gm, 0.0)

    def test_ee07_at_threshold_is_cutoff(self):
        op = solve(Bias(device="emosfet", mode="fixed", vdd=15.0, rd=2e3,
                        vg=2.0, vt=2.0, k=1e-3))
        self.assertEqual(op.region, CUTOFF)
        self.assertAlmostEqual(op.id, 0.0)
        self.assertAlmostEqual(op.vds, 15.0, places=6)

    def test_ee08_emosfet_divider(self):
        op = solve(Bias(device="emosfet", mode="divider", vdd=15.0, rd=2e3,
                        rs=500.0, r1=200e3, r2=100e3, vt=2.0, k=0.5e-3))
        self.assertEqual(op.region, SATURATION)
        self.assertAlmostEqual(op.vg, 5.0, places=9)
        self.assertAlmostEqual(op.id * 1000, 2.0, places=6)
        self.assertAlmostEqual(op.vgs, 4.0, places=6)
        self.assertAlmostEqual(op.vs, 1.0, places=6)
        self.assertAlmostEqual(op.vd, 11.0, places=6)
        self.assertAlmostEqual(op.vds, 10.0, places=6)
        self.assertAlmostEqual(op.vds_sat, 2.0, places=6)
        self.assertAlmostEqual(op.gm * 1000, 2.0, places=6)

    def test_ee09_emosfet_feedback_picks_physical_root(self):
        op = solve(Bias(device="emosfet", mode="feedback", vdd=12.0, rd=2e3,
                        vt=2.0, k=1e-3))
        self.assertEqual(op.region, SATURATION)
        self.assertAlmostEqual(op.id * 1000, 4.0, places=6)
        self.assertAlmostEqual(op.vgs, 4.0, places=6)
        self.assertAlmostEqual(op.vd, 4.0, places=6)
        self.assertAlmostEqual(op.vg, 4.0, places=6)
        self.assertAlmostEqual(op.vs, 0.0, places=9)
        self.assertAlmostEqual(op.vds, 4.0, places=6)
        self.assertAlmostEqual(op.vds_sat, 2.0, places=6)
        self.assertAlmostEqual(op.gm * 1000, 4.0, places=6)

    def test_dmosfet_fixed_cutoff_below_vp(self):
        op = solve(Bias(device="dmosfet", mode="fixed", vdd=15.0, rd=2e3,
                        vg=-5.0, idss=8e-3, vp=-4.0))
        self.assertEqual(op.region, CUTOFF)
        self.assertAlmostEqual(op.id, 0.0)
        self.assertAlmostEqual(op.vgs, -5.0, places=6)
        self.assertAlmostEqual(op.vds, 15.0, places=6)

    def test_emosfet_divider_cutoff_when_vg_below_vt(self):
        op = solve(Bias(device="emosfet", mode="divider", vdd=5.0, rd=2e3,
                        rs=500.0, r1=400e3, r2=100e3, vt=2.0, k=1e-3))
        self.assertEqual(op.region, CUTOFF)
        self.assertAlmostEqual(op.id, 0.0)
        self.assertAlmostEqual(op.vg, 1.0, places=6)
        self.assertAlmostEqual(op.vgs, 1.0, places=6)
        self.assertAlmostEqual(op.vds, 5.0, places=6)

    def test_emosfet_feedback_cutoff_when_vdd_below_vt(self):
        op = solve(Bias(device="emosfet", mode="feedback", vdd=2.0, rd=2e3,
                        vt=2.0, k=1e-3))
        self.assertEqual(op.region, CUTOFF)
        self.assertAlmostEqual(op.id, 0.0)
        self.assertAlmostEqual(op.vg, 2.0, places=6)
        self.assertAlmostEqual(op.vgs, 2.0, places=6)
        self.assertAlmostEqual(op.vds, 2.0, places=6)

    def test_emosfet_fixed_can_be_ohmic(self):
        op = solve(Bias(device="emosfet", mode="fixed", vdd=5.0, rd=10e3,
                        vg=4.0, vt=2.0, k=1e-3))
        self.assertEqual(op.region, OHMIC)
        self.assertEqual(op.model, "triode")
        self.assertAlmostEqual(op.id * 1000, 0.487423, places=4)
        self.assertAlmostEqual(op.vds, 0.125767, places=4)
        self.assertAlmostEqual(op.vgs, 4.0, places=6)
        self.assertAlmostEqual(op.vds_sat, 2.0, places=6)
        self.assertAlmostEqual(op.gm * 1000, 2.0 * 1e-3 * op.vds * 1000, places=6)

    def test_jfet_fixed_negative_vgg_is_gate_forward(self):
        with self.assertRaises(SolverError) as ctx:
            solve(Bias(mode="fixed", vdd=15.0, rd=2e3, vgg=-1.0,
                       idss=8e-3, vp=-4.0))
        self.assertEqual(ctx.exception.code, "gate_forward")

    def test_unknown_device_mode_pair_is_value_error(self):
        with self.assertRaises(ValueError):
            solve(Bias(device="emosfet", mode="self", vdd=15.0, rd=2e3,
                       rs=1e3, vt=2.0, k=1e-3))
        with self.assertRaises(ValueError):
            solve(Bias(device="jfet", mode="feedback", vdd=12.0, rd=2e3,
                       vt=2.0, k=1e-3))


if __name__ == "__main__":
    unittest.main()
