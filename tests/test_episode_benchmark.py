import unittest

from run_episode_benchmark import run_episode_benchmark


class EpisodeBenchmarkTests(unittest.TestCase):
    def test_episode_benchmark_reports_delayed_and_misspecified_modes(self):
        result = run_episode_benchmark(seeds=range(3), episodes_per_seed=10, horizon=20)
        self.assertEqual(result["protocol"]["episodes_per_seed"], 10)
        self.assertEqual(set(result["summary"]), {
            "immediate_no_gate", "immediate_gate", "delayed_no_gate",
            "delayed_gate_aware", "delayed_gate_misspecified",
        })
        for mode in result["summary"].values():
            self.assertEqual(mode["episodes"], 30)
            self.assertGreaterEqual(mode["mean_blocked_duration_steps"], 0)
            self.assertGreaterEqual(mode["episode_failure_rate"], 0)
            self.assertLessEqual(mode["episode_failure_rate"], 1)
        self.assertIn(
            "delayed_gate_misspecified_minus_delayed_no_gate",
            result["paired_seed_differences"],
        )

    def test_episode_benchmark_is_reproducible(self):
        a = run_episode_benchmark(seeds=range(2), episodes_per_seed=5, horizon=10)
        b = run_episode_benchmark(seeds=range(2), episodes_per_seed=5, horizon=10)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
