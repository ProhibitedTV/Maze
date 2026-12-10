import unittest
from benchmark_render import RendererMismatchError, check_renderer, summary

class BenchmarkTests(unittest.TestCase):
    def test_percentiles_and_budget(self):
        s=summary(list(range(1,101)))
        self.assertEqual(s["samples"],100)
        self.assertEqual(s["median_ms"],50.5)
        self.assertEqual(s["p95_ms"],95)
        self.assertEqual(s["p99_ms"],99)
        self.assertEqual(s["worst_ms"],100)
        self.assertEqual(s["over_16_67_ms"],84)

    def test_expected_renderer_validates_literal_name_case_insensitively(self):
        check_renderer("NVIDIA GeForce RTX 3060/PCIe/SSE2", "rtx 3060")
        check_renderer("llvmpipe (LLVM 21.1.8, 256 bits)", None)
        check_renderer("llvmpipe (LLVM 21.1.8, 256 bits)", "LLVM 21.1.8")

    def test_expected_renderer_rejects_software_or_unknown(self):
        for actual in ("llvmpipe (LLVM 21.1.8, 256 bits)", "unknown"):
            with self.subTest(actual=actual):
                with self.assertRaisesRegex(RendererMismatchError, "expected OpenGL renderer.*RTX 3060.*no benchmark was run"):
                    check_renderer(actual, "RTX 3060")

    def test_invalid_values(self):
        for values in ([],[0],[-1],[float("inf")],[float("nan")]):
            with self.assertRaises(ValueError):
                summary(values)
