import io, json, sys, tempfile, unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from subnet_pulse.core import (Snapshot, analyze, diff, grade, hhi, gini,
                               median, top_share, validate_snapshot)
from subnet_pulse.cli import main
from subnet_pulse.rpc import RpcError, chain_health

ROOT = Path(__file__).parents[1]

def snap(neurons, **kw):
    return Snapshot.from_dict({"netuid": 1, "block": 1000, "neurons": neurons, **kw})

class TestMath(unittest.TestCase):
    def test_hhi_equal(self): self.assertAlmostEqual(hhi([1,1,1,1]), 0.25)
    def test_hhi_monopoly(self): self.assertEqual(hhi([10,0,0]), 1.0)
    def test_hhi_empty(self): self.assertEqual(hhi([]), 0.0)
    def test_gini_equal(self): self.assertAlmostEqual(gini([5,5,5]), 0.0)
    def test_gini_unequal(self): self.assertGreater(gini([0,0,10]), 0.5)
    def test_top_share(self): self.assertAlmostEqual(top_share([10,1,1],1), 10/12)
    def test_median_odd(self): self.assertEqual(median([3,1,2]), 2.0)
    def test_median_even(self): self.assertEqual(median([1,2,3,4]), 2.5)
    def test_grade_bands(self):
        self.assertEqual([grade(s) for s in (95,85,75,65,10)],
                         ["A","B","C","D","F"])

class TestValidation(unittest.TestCase):
    def test_missing_neurons(self):
        with self.assertRaises(ValueError): Snapshot.from_dict({})
    def test_neurons_not_list(self):
        with self.assertRaises(ValueError): Snapshot.from_dict({"neurons": {}})
    def test_empty_neurons(self):
        with self.assertRaises(ValueError): Snapshot.from_dict({"neurons": []})
    def test_missing_uid(self):
        with self.assertRaises(ValueError): snap([{"stake": 1}])
    def test_duplicate_uid(self):
        with self.assertRaises(ValueError): snap([{"uid": 1}, {"uid": 1}])
    def test_negative_stake(self):
        with self.assertRaises(ValueError): snap([{"uid": 1, "stake": -5}])
    def test_incentive_over_one(self):
        with self.assertRaises(ValueError): snap([{"uid": 1, "incentive": 1.5}])
    def test_string_stake_rejected(self):
        with self.assertRaises(ValueError): snap([{"uid": 1, "stake": "10"}])
    def test_bool_uid_rejected(self):
        with self.assertRaises(ValueError): snap([{"uid": True}])
    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError): snap([{"uid": 1, "stake": float("inf")}])
    def test_last_update_after_block(self):
        with self.assertRaises(ValueError): snap([{"uid": 1, "last_update": 2000}])
    def test_validate_summary(self):
        s = validate_snapshot({"netuid": 7, "block": 5, "neurons": [
            {"uid": 0, "validator_permit": True, "active": True}, {"uid": 1}]})
        self.assertTrue(s["valid"]); self.assertEqual(s["validators"], 1)

class TestAnalyze(unittest.TestCase):
    def setUp(self):
        self.a = Snapshot.from_dict(json.load(open(ROOT/"examples/snapshot-a.json")))
        self.b = Snapshot.from_dict(json.load(open(ROOT/"examples/snapshot-b.json")))
    def test_metrics(self):
        m = analyze(self.a)
        self.assertEqual(m["neurons"], 64); self.assertEqual(m["validators"], 8)
        self.assertTrue(0 <= m["health_score"] <= 100)
    def test_new_analytics_present(self):
        m = analyze(self.a)
        for k in ("emission_hhi", "emission_gini", "incentive_gini",
                  "validator_stake_share", "stake_median", "incentive_median",
                  "emission_median", "grade", "score_components", "alert_counts"):
            self.assertIn(k, m)
    def test_score_components_sum(self):
        m = analyze(self.a)
        expect = max(0.0, min(100.0, 100 + sum(m["score_components"].values())))
        self.assertAlmostEqual(m["health_score"], round(expect, 1), places=1)
    def test_alerts_have_severity(self):
        alerts = analyze(self.a)["alerts"]
        self.assertTrue(alerts)
        for a in alerts:
            self.assertIn(a["severity"], ("critical", "warning", "info"))
            self.assertIn("code", a)
    def test_alerts_fire(self):
        codes = {a["code"] for a in analyze(self.a)["alerts"]}
        self.assertIn("STALE_NEURONS", codes)
        self.assertIn("DIVERGENT_VALIDATORS", codes)
    def test_no_validators_critical(self):
        m = analyze(snap([{"uid": 0, "active": True}]))
        self.assertIn("NO_VALIDATORS", {a["code"] for a in m["alerts"]})
        self.assertEqual(m["alert_counts"]["critical"], 1)
    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            analyze(Snapshot(netuid=1, block=1, neurons=[]))

class TestDiff(unittest.TestCase):
    def setUp(self):
        self.a = Snapshot.from_dict(json.load(open(ROOT/"examples/snapshot-a.json")))
        self.b = Snapshot.from_dict(json.load(open(ROOT/"examples/snapshot-b.json")))
    def test_diff_joined_left(self):
        d = diff(self.a, self.b)
        self.assertIn(64, d["joined_uids"]); self.assertIn(63, d["left_uids"])
        self.assertTrue(d["top_incentive_movers"])
    def test_diff_deltas(self):
        d = diff(self.a, self.b)
        self.assertAlmostEqual(d["health_delta"],
                               round(d["health_after"] - d["health_before"], 1))
        self.assertEqual(d["active_delta"], d["active_after"] - d["active_before"])
        self.assertEqual(d["validator_delta"],
                         d["validators_after"] - d["validators_before"])
        for k in ("alerts_new", "alerts_resolved", "alerts_persistent"):
            self.assertIn(k, d)
    def test_diff_netuid_mismatch(self):
        other = Snapshot.from_dict({"netuid": 2, "block": 1, "neurons": [{"uid": 0}]})
        with self.assertRaises(ValueError): diff(self.a, other)

class TestCli(unittest.TestCase):
    def run_cli(self, argv, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "stdin", io.StringIO(stdin)), \
             redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()
    def test_cli_analyze(self):
        code, out, _ = self.run_cli(["analyze", str(ROOT/"examples/snapshot-a.json"), "--json"])
        self.assertEqual(code, 0); self.assertIn("health_score", json.loads(out))
    def test_cli_diff(self):
        code, _, _ = self.run_cli(["diff", str(ROOT/"examples/snapshot-a.json"),
                                   str(ROOT/"examples/snapshot-b.json")])
        self.assertEqual(code, 0)
    def test_cli_missing_file(self):
        code, _, err = self.run_cli(["analyze", "/nonexistent.json"])
        self.assertEqual(code, 1); self.assertIn("error:", err)
    def test_cli_validate(self):
        code, out, _ = self.run_cli(["validate", str(ROOT/"examples/snapshot-a.json")])
        self.assertEqual(code, 0); self.assertTrue(json.loads(out)["valid"])
    def test_cli_stdin(self):
        data = (ROOT/"examples/snapshot-a.json").read_text()
        code, out, _ = self.run_cli(["analyze", "-", "--json"], stdin=data)
        self.assertEqual(code, 0); self.assertEqual(json.loads(out)["neurons"], 64)
    def test_cli_fail_under_trips(self):
        code, _, err = self.run_cli(
            ["analyze", str(ROOT/"examples/snapshot-a.json"), "--fail-under", "99"])
        self.assertEqual(code, 2); self.assertIn("below --fail-under", err)
    def test_cli_fail_under_passes(self):
        code, _, _ = self.run_cli(
            ["analyze", str(ROOT/"examples/snapshot-a.json"), "--fail-under", "1"])
        self.assertEqual(code, 0)
    def test_cli_output_file(self):
        with tempfile.TemporaryDirectory() as td:
            target = str(Path(td) / "report.md")
            code, _, _ = self.run_cli(
                ["analyze", str(ROOT/"examples/snapshot-a.json"), "-o", target])
            self.assertEqual(code, 0)
            self.assertIn("Health score", Path(target).read_text())
    def test_cli_bad_json(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.json"; bad.write_text("{nope")
            code, _, err = self.run_cli(["analyze", str(bad)])
            self.assertEqual(code, 1); self.assertIn("invalid JSON", err)

class TestRpcErrors(unittest.TestCase):
    def test_bad_endpoint_scheme(self):
        with self.assertRaises(RpcError): chain_health("ftp://example.com")
    def test_websocket_rejected_cleanly(self):
        with self.assertRaises(RpcError): chain_health("wss://example.com")
    def test_bad_timeout(self):
        with self.assertRaises(RpcError): chain_health(timeout=0)

if __name__ == "__main__":
    unittest.main()
