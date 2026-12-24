import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from zepa_sdk import Tool, ToolRegistry, grant_covers, validate_input  # noqa: E402


def registry():
    r = ToolRegistry(grants=["fs.read:./data", "pure:"], max_steps=10)
    r.define(Tool("read_note", lambda i: {"path": i["path"]},
                  input_schema={"path": "string"}, permission="fs.read"))
    r.define(Tool("write_note", lambda i: {"written": True},
                  input_schema={"path": "string", "content": "string"},
                  permission="fs.write"))
    r.define(Tool("summarize", lambda i: i["text"][:4],
                  input_schema={"text": "string"}, permission="pure"))
    return r


class TestAgent(unittest.TestCase):
    def test_granted_denied_schema(self):
        r = registry()
        self.assertTrue(r.call("read_note", {"path": "./data/n.txt"},
                               resource="./data/n.txt")["ok"])
        self.assertEqual(r.call("write_note", {"path": "./data/n.txt", "content": "x"},
                                resource="./data/n.txt")["error"], "permission_denied")
        bad = r.call("summarize", {})
        self.assertEqual((bad["error"], bad["missing"]), ("schema_error", "text"))
        self.assertEqual([e["permission"] for e in r.audit],
                         ["allowed", "denied", "not_checked"])
        self.assertRegex(r.audit[0]["input_hash"], r"^[0-9a-f]{64}$")
        self.assertRegex(r.audit[0]["output_hash"], r"^[0-9a-f]{64}$")

    def test_type_unknown_budget(self):
        self.assertFalse(validate_input({"n": "number"}, {"n": "x"})["ok"])
        r = ToolRegistry(max_steps=1)
        r.define(Tool("pure", lambda i: 1))
        self.assertEqual(r.call("nope")["error"], "unknown_tool")
        self.assertEqual(r.call("pure")["error"], "budget_exceeded")

    def test_grants(self):
        self.assertTrue(grant_covers(["fs.read:./data"], "fs.read", "./data/a/b"))
        self.assertFalse(grant_covers(["fs.read:./data"], "fs.read", "./database"))
        self.assertTrue(grant_covers(["pure:"], "pure", ""))

    def test_timeout_retry(self):
        r = ToolRegistry(grants=["pure:"])
        calls = {"n": 0}
        def flaky(i):
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("boom")
            return "ok"
        r.define(Tool("flaky", flaky, permission="pure", retry=1))
        r.define(Tool("slow", lambda i: time.sleep(0.3), permission="pure", timeout=0.02))
        self.assertEqual(r.call("flaky")["output"], "ok")
        self.assertEqual(r.call("slow")["error"], "timeout")


if __name__ == "__main__":
    unittest.main()
