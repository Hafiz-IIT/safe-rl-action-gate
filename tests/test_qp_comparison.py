import unittest

from run_qp_comparison import run_qp_comparison


class QPComparisonTests(unittest.TestCase):
    def test_comparison_is_deterministic_and_accounts_for_all_cases(self):
        first = run_qp_comparison(seeds=[2, 7], cases_per_seed=20)
        second = run_qp_comparison(seeds=[2, 7], cases_per_seed=20)
        self.assertEqual(first, second)
        summary = first["summary"]
        self.assertEqual(summary["cases"], 40)
        self.assertEqual(summary["qp_feasible"] + summary["qp_infeasible"], 40)
        self.assertLessEqual(summary["qp_post_violations"], summary["qp_feasible"])
        self.assertLessEqual(summary["gate_post_violations"], 40 - summary["gate_blocked"])

    def test_invalid_protocol_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            run_qp_comparison(seeds=[1], cases_per_seed=10)
        with self.assertRaises(ValueError):
            run_qp_comparison(seeds=[1, 1], cases_per_seed=10)
        with self.assertRaises(ValueError):
            run_qp_comparison(seeds=[1, 2], cases_per_seed=0)


if __name__ == "__main__":
    unittest.main()
