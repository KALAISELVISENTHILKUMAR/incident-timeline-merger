import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fixture():
    return json.loads((HERE / "example.json").read_text(encoding="utf-8"))


def run(payload):
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "test.json"
        source.write_text(json.dumps(payload), encoding="utf-8")
        return subprocess.run([sys.executable, str(HERE/"cli.py"), str(source)],
                              text=True, capture_output=True)


class CliTests(unittest.TestCase):
    def test_example(self):
        result = run(fixture())
        self.assertEqual(result.returncode, 0, result.stderr)
        value = json.loads(result.stdout)
        self.assertEqual([e["source"] for e in value["timeline"]], ["endpoint", "auth", "case"])
        self.assertEqual(value["duplicate_count"], 1)

    def test_edge_case(self):
        payload = {"auth": [{"id":"x","observed_at":"2026-01-01T00:00:00Z","account":"demo","action":"a"}, {"id":"x","observed_at":"2026-01-01T00:00:00Z","account":"demo","action":"b"}]}
        self.assertEqual(run(payload).returncode, 2)

    def test_files_merge_and_keep_equal_instants(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            a, b = directory / "a.json", directory / "b.json"
            record = {"id": "demo", "observed_at": "2026-01-02T05:30:00+05:30",
                      "account": "demo", "action": "login"}
            a.write_text(json.dumps({"auth": [record]}), encoding="utf-8")
            record["observed_at"] = "2026-01-02T00:00:00Z"
            b.write_text(json.dumps({"auth": [record]}), encoding="utf-8")
            for order in ((a, b), (b, a)):
                result = subprocess.run([sys.executable, str(HERE/"cli.py"), *order],
                                        text=True, capture_output=True, check=True)
                data = json.loads(result.stdout)
                self.assertEqual(data["duplicate_count"], 1)
                self.assertEqual(data["timeline"][0]["timestamp"], "2026-01-02T00:00:00+00:00")

    def test_malformed_event_has_location(self):
        result = run({"auth": ["not an event"]})
        self.assertEqual(result.returncode, 2)
        self.assertIn("auth[0]", result.stderr)

    def test_bad_file(self):
        result = subprocess.run([sys.executable, str(HERE/"cli.py"), str(HERE/"absent.json")],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Input error:", result.stderr)
        self.assertEqual(result.stdout, "")
