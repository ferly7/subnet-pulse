import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from subnet_pulse.core import Snapshot, analyze, diff, hhi, gini, top_share
from subnet_pulse.cli import main

ROOT = Path(__file__).parents[1]

class TestMath(unittest.TestCase):
    def test_hhi_equal(self): self.assertAlmostEqual(hhi([1,1,1,1]), 0.25)
    def test_hhi_monopoly(self): self.assertEqual(hhi([10,0,0]), 1.0)
    def test_hhi_empty(self): self.assertEqual(hhi([]), 0.0)
    def test_gini_equal(self): self.assertAlmostEqual(gini([5,5,5]), 0.0)
    def test_top_share(self): self.assertAlmostEqual(top_share([10,1,1],1), 10/12)

class TestAnalyze(unittest.TestCase):
    def setUp(self):
        self.a = Snapshot.from_dict(json.load(open(ROOT/"examples/snapshot-a.json")))
        self.b = Snapshot.from_dict(json.load(open(ROOT/"examples/snapshot-b.json")))
    def test_metrics(self):
        m = analyze(self.a)
        self.assertEqual(m["neurons"], 64); self.assertEqual(m["validators"], 8)
        self.assertTrue(0 <= m["health_score"] <= 100)
    def test_alerts_fire(self):
        alerts = " ".join(analyze(self.a)["alerts"])
        self.assertIn("STALE_NEURONS", alerts)
        self.assertIn("DIVERGENT_VALIDATORS", alerts)
    def test_diff(self):
        d = diff(self.a, self.b)
        self.assertIn(64, d["joined_uids"]); self.assertIn(63, d["left_uids"])
        self.assertTrue(d["top_incentive_movers"])
    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            analyze(Snapshot(netuid=1, block=1, neurons=[]))
    def test_cli_analyze(self):
        self.assertEqual(main(["analyze", str(ROOT/"examples/snapshot-a.json"), "--json"]), 0)
    def test_cli_diff(self):
        self.assertEqual(main(["diff", str(ROOT/"examples/snapshot-a.json"),
                               str(ROOT/"examples/snapshot-b.json")]), 0)
    def test_cli_missing_file(self):
        self.assertEqual(main(["analyze", "/nonexistent.json"]), 1)

if __name__ == "__main__":
    unittest.main()
