import unittest
from benchmark_render import summary

class BenchmarkTests(unittest.TestCase):
    def test_percentiles_and_budget(self):
        s=summary(list(range(1,101)))
        self.assertEqual(s["samples"],100)
        self.assertEqual(s["median_ms"],50.5)
        self.assertEqual(s["p95_ms"],95)
        self.assertEqual(s["p99_ms"],99)
        self.assertEqual(s["worst_ms"],100)
        self.assertEqual(s["over_16_67_ms"],84)

    def test_invalid_values(self):
        for values in ([],[0],[-1],[float("inf")],[float("nan")]):
            with self.assertRaises(ValueError):
                summary(values)
