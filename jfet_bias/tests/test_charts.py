import unittest

from jfet_bias.charts import build_chart_data, device_current, transfer_series, output_series
from jfet_bias.solver import Bias, solve


def on_segment(x, y, segment, tol=1e-2):
    (x1, y1), (x2, y2) = segment
    cross = (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
    scale = max(abs(x2 - x1), abs(y2 - y1), 1.0)
    if abs(cross) > tol * scale:
        return False
    return min(x1, x2) - tol <= x <= max(x1, x2) + tol and min(y1, y2) - tol <= y <= max(y1, y2) + tol


def curve_value_at(points, x):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if x1 <= x <= x2 and x2 > x1:
            return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    raise AssertionError(f"no curve segment covers x={x}")


class JfetChart(unittest.TestCase):
    def setUp(self):
        self.bias = Bias(mode="self", vdd=15.0, rd=2e3, rs=1e3, idss=8e-3, vp=-4.0)
        self.op = solve(self.bias)
        self.data = build_chart_data(self.op, self.bias)

    def test_transfer_has_q_on_curve_and_bias_line(self):
        transfer = self.data["transfer"]
        self.assertEqual(transfer["x_min"], -4.0)
        self.assertEqual(transfer["x_max"], 0.5)
        self.assertEqual(transfer["q"], [-2.0, 2.0])
        self.assertAlmostEqual(curve_value_at(transfer["curve"], -2.0), 2.0, places=1)
        self.assertTrue(on_segment(-2.0, 2.0, transfer["bias_line"]))
        self.assertIn("IDSS", transfer["curve_label"])
        self.assertIn("RS", transfer["bias_label"])

    def test_output_has_q_on_load_line_and_on_its_curve(self):
        output = self.data["output"]
        self.assertEqual(output["q"], [9.0, 2.0])
        self.assertTrue(on_segment(9.0, 2.0, output["load_line"]))
        self.assertAlmostEqual(output["load_line"][0][1], 5.0, places=3)
        q_curve = next(c for c in output["curves"] if c["label"].startswith("VGS = -2"))
        self.assertAlmostEqual(curve_value_at(q_curve["points"], 9.0), 2.0, places=1)
        self.assertGreaterEqual(output["y_max"], 5.0)

    def test_j5_ohmic_still_has_charts_with_q(self):
        bias = Bias(mode="self", vdd=6.0, rd=2e3, rs=1e3, idss=8e-3, vp=-4.0)
        op = solve(bias)
        data = build_chart_data(op, bias)
        qx, qy = data["output"]["q"]
        self.assertTrue(on_segment(qx, qy, data["output"]["load_line"]))
        self.assertTrue(on_segment(*data["transfer"]["q"], data["transfer"]["bias_line"]))


class DmosfetChart(unittest.TestCase):
    def test_ee04_transfer_extends_past_zero(self):
        bias = Bias(device="dmosfet", mode="fixed", vdd=15.0, rd=500.0,
                    vg=1.0, idss=8e-3, vp=-4.0)
        op = solve(bias)
        data = build_chart_data(op, bias)
        transfer = data["transfer"]
        self.assertEqual(transfer["x_min"], -4.0)
        self.assertGreaterEqual(transfer["x_max"], 1.0)
        self.assertEqual(transfer["q"], [1.0, 12.5])
        self.assertAlmostEqual(curve_value_at(transfer["curve"], 1.0), 12.5, places=2)
        self.assertTrue(on_segment(1.0, 12.5, transfer["bias_line"]))
        # bias line is vertical at VGS = +1 V
        self.assertEqual([p[0] for p in transfer["bias_line"]], [1.0, 1.0])

    def test_ee04_output_q_on_load_line_and_family_curve(self):
        bias = Bias(device="dmosfet", mode="fixed", vdd=15.0, rd=500.0,
                    vg=1.0, idss=8e-3, vp=-4.0)
        op = solve(bias)
        output = output_series(op, bias)
        self.assertEqual(output["q"], [8.75, 12.5])
        self.assertTrue(on_segment(8.75, 12.5, output["load_line"]))
        self.assertAlmostEqual(output["load_line"][0][1], 30.0, places=3)
        q_curve = next(c for c in output["curves"] if c["label"] == "VGS = 1 V")
        self.assertAlmostEqual(curve_value_at(q_curve["points"], 8.75), 12.5, places=1)

    def test_dmosfet_family_includes_positive_and_negative_vgs(self):
        bias = Bias(device="dmosfet", mode="self", vdd=15.0, rd=2e3, rs=1e3,
                    idss=8e-3, vp=-4.0)
        output = output_series(solve(bias), bias)
        labels = [c["label"] for c in output["curves"]]
        self.assertTrue(any(label.startswith("VGS = 2") for label in labels), labels)
        self.assertTrue(any(label.startswith("VGS = -3") for label in labels), labels)


class EmosfetChart(unittest.TestCase):
    def test_ee07_fixed_transfer_and_output(self):
        bias = Bias(device="emosfet", mode="fixed", vdd=15.0, rd=2e3,
                    vg=4.0, vt=2.0, k=1e-3)
        op = solve(bias)
        data = build_chart_data(op, bias)
        transfer = data["transfer"]
        self.assertEqual(transfer["x_min"], 0.0)
        self.assertGreaterEqual(transfer["x_max"], 4.0)
        self.assertEqual(transfer["q"], [4.0, 4.0])
        self.assertAlmostEqual(curve_value_at(transfer["curve"], 4.0), 4.0, places=2)
        self.assertTrue(on_segment(4.0, 4.0, transfer["bias_line"]))
        self.assertIn("K(VGS − VT)²", transfer["curve_label"])
        output = data["output"]
        self.assertEqual(output["vds_sat"], 2.0)
        self.assertIn("VT", output["vds_sat_label"])
        self.assertTrue(on_segment(7.0, 4.0, output["load_line"]))
        q_curve = next(c for c in output["curves"] if c["label"] == "VGS = 4 V")
        self.assertAlmostEqual(curve_value_at(q_curve["points"], 7.0), 4.0, places=1)

    def test_ee08_divider_q_on_its_curve_and_bias_line(self):
        bias = Bias(device="emosfet", mode="divider", vdd=15.0, rd=2e3, rs=500.0,
                    r1=200e3, r2=100e3, vt=2.0, k=0.5e-3)
        op = solve(bias)
        data = build_chart_data(op, bias)
        transfer = data["transfer"]
        self.assertEqual(transfer["q"], [4.0, 2.0])
        self.assertTrue(on_segment(4.0, 2.0, transfer["bias_line"]))
        self.assertAlmostEqual(curve_value_at(transfer["curve"], 4.0), 2.0, places=2)
        output = data["output"]
        self.assertTrue(on_segment(10.0, 2.0, output["load_line"]))
        q_curve = next(c for c in output["curves"] if c["label"] == "VGS = 4 V")
        self.assertAlmostEqual(curve_value_at(q_curve["points"], 10.0), 2.0, places=1)

    def test_ee09_feedback_q_on_its_curve_and_bias_line(self):
        bias = Bias(device="emosfet", mode="feedback", vdd=12.0, rd=2e3,
                    vt=2.0, k=1e-3)
        op = solve(bias)
        data = build_chart_data(op, bias)
        transfer = data["transfer"]
        self.assertEqual(transfer["q"], [4.0, 4.0])
        self.assertTrue(on_segment(4.0, 4.0, transfer["bias_line"]))
        self.assertEqual(transfer["bias_line"][0][0], 12.0)
        self.assertAlmostEqual(curve_value_at(transfer["curve"], 4.0), 4.0, places=2)
        output = data["output"]
        self.assertTrue(on_segment(4.0, 4.0, output["load_line"]))
        self.assertEqual(output["load_line"][0][1], 6.0)
        q_curve = next(c for c in output["curves"] if c["label"] == "VGS = 4 V")
        self.assertAlmostEqual(curve_value_at(q_curve["points"], 4.0), 4.0, places=1)

    def test_emosfet_cutoff_charts_stay_in_bounds(self):
        bias = Bias(device="emosfet", mode="fixed", vdd=15.0, rd=2e3,
                    vg=1.0, vt=2.0, k=1e-3)
        op = solve(bias)
        data = build_chart_data(op, bias)
        self.assertTrue(data["output"]["cutoff"])
        self.assertEqual(data["transfer"]["q"], [1.0, 0.0])
        self.assertEqual(data["output"]["q"], [15.0, 0.0])
        self.assertTrue(on_segment(1.0, 0.0, data["transfer"]["bias_line"]))
        self.assertLess(data["output"]["vds_sat"], 0.0)


class DeviceModel(unittest.TestCase):
    def test_emosfet_current_is_zero_below_vt(self):
        bias = Bias(device="emosfet", mode="fixed", vdd=15.0, rd=2e3,
                    vg=4.0, vt=2.0, k=1e-3)
        self.assertAlmostEqual(device_current(bias, 4.0, 7.0), 4e-3)
        self.assertAlmostEqual(device_current(bias, 4.0, 1.0), 1e-3 * (2 * 2 * 1 - 1))
        self.assertEqual(device_current(bias, 1.5, 7.0), 0.0)

    def test_dmosfet_current_above_idss(self):
        bias = Bias(device="dmosfet", mode="fixed", vdd=15.0, rd=500.0,
                    vg=1.0, idss=8e-3, vp=-4.0)
        self.assertAlmostEqual(device_current(bias, 1.0, 8.75), 12.5e-3)
        self.assertEqual(device_current(bias, -5.0, 8.75), 0.0)


if __name__ == "__main__":
    unittest.main()
