"""Integration test: write records to a running foreground process."""
import json
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
from threading import Thread
import unittest

HERE = Path(__file__).resolve().parent


class LiveSessionTest(unittest.TestCase):
    def setUp(self):
        self.proc=subprocess.Popen([sys.executable,"live.py"],cwd=HERE,text=True,
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.queue=Queue()
        self.lines=[json.loads(x) for x in (HERE/"live-demo.jsonl").read_text().splitlines()]

        def read():
            for line in self.proc.stdout:
                self.queue.put(json.loads(line))

        Thread(target=read,daemon=True).start()

        def cleanup():
            if self.proc.poll() is None:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            self.proc.stdin.close()
            self.proc.stdout.close()
            self.proc.stderr.close()

        self.addCleanup(cleanup)
        self.assertEqual(self.queue.get(timeout=5)["status"],"ready")

    def feed(self,row):
        self.proc.stdin.write(json.dumps(row)+"\n")
        self.proc.stdin.flush()
        return self.queue.get(timeout=5)

    def test_live_revisions_and_evidence(self):
        first=self.feed(self.lines[0])
        self.assertEqual(first["accepted_sequence"],1)
        earlier=self.feed(self.lines[1])
        self.assertEqual([x["id"] for x in earlier["timeline"]],["e","a"])
        same=self.feed(self.lines[2])
        self.assertTrue(same["duplicate"])
        self.assertEqual(same["timeline"][1]["arrival_sequences"],[1,3])
        broken={"source":"auth","event":{**self.lines[0]["event"],"action":"new-code"}}
        self.assertEqual(self.feed(broken)["status"],"rejected")
        self.assertEqual(self.feed(self.lines[3])["accepted_sequence"],4)

    def test_partial_record_waits_then_eof_is_rejected(self):
        self.proc.stdin.write('{"unfinished":')
        self.proc.stdin.flush()
        with self.assertRaises(Empty):
            self.queue.get(timeout=0.2)
        self.proc.stdin.close()
        self.assertEqual(self.queue.get(timeout=5)["status"],"rejected")
        self.assertEqual(self.queue.get(timeout=5)["status"],"stopped")
        self.assertEqual(self.proc.wait(timeout=5),2)
