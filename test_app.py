import csv, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import app

class RescueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
    def tearDown(self):
        self.tmp.cleanup()
    def test_stale_never_calls(self):
        with patch.object(app, "vomyra_mcp", wraps=app.vomyra_mcp) as voice:
            results = app.run(out=self.out)
        self.assertEqual(voice.call_count, 2)
        self.assertEqual(results[2]["status"], "blocked")
        self.assertEqual(results[2]["call_id"], "")
    def test_one_task_even_after_rerun(self):
        app.run(out=self.out); app.run(out=self.out)
        for name in ("reschedules.csv", "callback_tasks.csv"):
            with (self.out / name).open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 1)
    def test_mcp_returns_stable_call_id(self):
        first = app.run(out=self.out); second = app.run(out=self.out)
        self.assertTrue(first[0]["call_id"].startswith("sim_call_"))
        self.assertEqual(first[0]["call_id"], second[0]["call_id"])
    def test_failure_goes_to_human(self):
        results = app.failure_demo(self.out)
        self.assertEqual(results[1]["status"], "failed: sent to human")
        self.assertEqual(results[1]["call_id"], "")
        self.assertEqual(results[2]["status"], "blocked")

if __name__ == "__main__":
    unittest.main()
