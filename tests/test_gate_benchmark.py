import unittest

from run_gate_benchmark import run_benchmark


class GateBenchmarkTests(unittest.TestCase):
    def test_benchmark_reports_raw_and_post_gate_violations(self):
        result = run_benchmark(seeds=range(3), cases_per_seed=50)
        summary = result["summary"]
        self.assertEqual(summary["cases"], 150)
        self.assertGreater(summary["raw_violations"], 0)
        self.assertEqual(summary["post_gate_violations"], 0)
        self.assertEqual(summary["post_gate_violation_rate"], 0.0)

    def test_benchmark_is_reproducible(self):
        self.assertEqual(run_benchmark(seeds=range(2), cases_per_seed=20),
                         run_benchmark(seeds=range(2), cases_per_seed=20))

    def test_invalid_seed_and_case_counts_are_rejected(self):
        with self.assertRaises(ValueError):
            run_benchmark(seeds=[1], cases_per_seed=20)
        with self.assertRaises(ValueError):
            run_benchmark(seeds=[1, 2], cases_per_seed=0)


if __name__ == "__main__":
    unittest.main()
