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


if __name__ == "__main__":
    unittest.main()
