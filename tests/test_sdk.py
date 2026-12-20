import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from zap_sdk import ZapClient, ZapCliError, parse_check_json  # noqa: E402

FAKE = os.path.join(os.path.dirname(__file__), "fake-zap.mjs")


class TestSdk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zap = ZapClient(binary=FAKE)

    def test_check_ok(self):
        r = self.zap.check("good")
        self.assertTrue(r.ok)
        self.assertEqual(r.schema_version, 1)
        self.assertEqual(r.diagnostics, [])

    def test_check_failure(self):
        r = self.zap.check("bad")
        self.assertFalse(r.ok)
        self.assertEqual(r.diagnostics[0].code, "ZAP-TYPE-001")
        self.assertEqual(r.exit_code, 1)

    def test_legacy_normalized(self):
        r = self.zap.check("legacy-bad")
        self.assertIsNone(r.schema_version)
        self.assertEqual(r.diagnostics[0].line, 2)

    def test_usage_raises(self):
        with self.assertRaises(ZapCliError):
            self.zap.check("usage")

    def test_run_version_doctor(self):
        self.assertIn("hello from zap", self.zap.run("main.zp").stdout)
        self.assertEqual(self.zap.version(), "zap 2.11.19")
        self.assertTrue(self.zap.doctor()["payload"]["ok"])

    def test_test_build_init_add_remove_clean(self):
        self.assertTrue(self.zap.test(".")["payload"]["ok"])
        self.assertEqual(self.zap.build(".")["payload"]["schema"], "zap.build")
        self.assertIn("init ok", self.zap.init("demo").stdout)
        self.assertIn("add ok", self.zap.add("pkg").stdout)
        self.assertIn("remove ok", self.zap.remove("pkg").stdout)
        self.assertIn("clean ok", self.zap.clean(".").stdout)

    def test_parse_rejects_non_json(self):
        with self.assertRaises(ZapCliError):
            parse_check_json("nope")


if __name__ == "__main__":
    unittest.main()
