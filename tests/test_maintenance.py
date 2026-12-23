import codecs
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


BASE = Path(__file__).resolve().parents[1]


class Maintenance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "input.json"
        self.data = (BASE / "examples/dt-export.json").read_text()

    def adapt(self):
        return subprocess.run([sys.executable, "-m", "vex_receipt", "adapt", str(self.path),
                               "--batch", "synthetic"], text=True, capture_output=True)

    def test_scope_is_never_widened(self):
        for scope in ([{"version":"1","status":"affected"}], [{"range":"vers:generic/1"}], None, "1", {}):
            with self.subTest(scope=scope):
                doc = json.loads(self.data)
                doc["vulnerabilities"][0]["affects"][1]["versions"] = scope
                self.path.write_text(json.dumps(doc))
                r = self.adapt()
                self.assertEqual(r.returncode, 2)
                self.assertIn("affects[1].versions", r.stderr)
                self.assertEqual(r.stdout, "")

    def test_empty_scope_and_omitted_scope_agree(self):
        self.path.write_text(self.data)
        a = self.adapt()
        doc = json.loads(self.data)
        doc["vulnerabilities"][0]["affects"][0]["versions"] = []
        self.path.write_text(json.dumps(doc))
        b = self.adapt()
        self.assertEqual((a.returncode, b.returncode), (0, 0))
        self.assertEqual(a.stdout, b.stdout)

    def test_utf16_endianness_with_bom(self):
        self.path.write_text(self.data)
        expected = self.adapt().stdout
        for bom, codec in ((codecs.BOM_UTF16_LE,"utf-16-le"), (codecs.BOM_UTF16_BE,"utf-16-be")):
            self.path.write_bytes(bom + self.data.encode(codec))
            r = self.adapt()
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, expected)

    def test_utf16_does_not_bypass_validation(self):
        for source in ('{"bomFormat":0,"bomFormat":1}', '{"x":'):
            self.path.write_bytes(codecs.BOM_UTF16_LE + source.encode("utf-16-le"))
            r = self.adapt()
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stdout, "")
            self.assertNotIn("Traceback", r.stderr)
