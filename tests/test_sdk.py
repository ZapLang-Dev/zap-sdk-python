import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import zepa_sdk  # noqa: E402
from zepa_sdk import ZepaClient, ZepaCliError, parse_check_json  # noqa: E402

FAKE = os.path.join(os.path.dirname(__file__), "fake-zepa.mjs")


class TestSdk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Via node + binary_args: no dependence on the fake's exec bit
        # surviving a GitHub web-UI upload.
        cls.zepa = ZepaClient(binary="node", binary_args=[FAKE])

    def test_defaults(self):
        self.assertEqual(ZepaClient().binary, "zepa")
        self.assertEqual(ZepaClient().binary_args, [])
        self.assertEqual(zepa_sdk.__version__, "0.2.0")

    def test_check_ok(self):
        r = self.zepa.check("good")
        self.assertTrue(r.ok)
        self.assertEqual(r.schema_version, 1)
        self.assertEqual(r.diagnostics, [])

    def test_check_failure(self):
        r = self.zepa.check("bad")
        self.assertFalse(r.ok)
        self.assertEqual(r.diagnostics[0].code, "ZEPA-TYPE-001")
        self.assertEqual(r.exit_code, 1)

    def test_legacy_normalized(self):
        r = self.zepa.check("legacy-bad")
        self.assertIsNone(r.schema_version)
        self.assertEqual(r.diagnostics[0].line, 2)

    def test_usage_raises(self):
        with self.assertRaises(ZepaCliError):
            self.zepa.check("usage")

    def test_run_version_doctor(self):
        self.assertIn("hello from zepa", self.zepa.run("main.zp").stdout)
        self.assertEqual(self.zepa.version(), "zepa 2.12.0")
        self.assertTrue(self.zepa.doctor()["payload"]["ok"])

    def test_test_build_init_add_remove_clean(self):
        self.assertTrue(self.zepa.test(".")["payload"]["ok"])
        self.assertEqual(self.zepa.build(".")["payload"]["schema"], "zepa.build")
        self.assertIn("init ok", self.zepa.init("demo").stdout)
        self.assertIn("add ok", self.zepa.add("pkg").stdout)
        self.assertIn("remove ok", self.zepa.remove("pkg").stdout)
        self.assertIn("clean ok", self.zepa.clean(".").stdout)

    def test_parse_rejects_non_json(self):
        with self.assertRaises(ZepaCliError):
            parse_check_json("nope")


if __name__ == "__main__":
    unittest.main()
