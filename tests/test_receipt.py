import contextlib
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from vex_receipt.core import Invalid, adapt, compare, load_json, snapshot
from vex_receipt.__main__ import main, render


ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


class Receipt(unittest.TestCase):
    def setUp(self):
        self.a = load_json(EX / "before.json")
        self.b = load_json(EX / "after.json")
        self.raw = load_json(EX / "dt-export.json")

    def pair(self):
        return compare(snapshot(self.a), snapshot(self.b))

    def test_independent_changes(self):
        alpha, beta = self.pair()["findings"]
        self.assertEqual(alpha["state"]["comparison"], "changed")
        self.assertEqual(beta["state"]["comparison"], "unchanged")
        self.assertEqual(beta["suppressed"], {"before":False,"after":True,"comparison":"changed"})

    def test_unchanged(self):
        self.b = self.a
        self.assertEqual(self.pair()["summary"]["unchanged"], 2)

    def test_unknown_not_false(self):
        del self.b["findings"][1]["suppressed"]
        self.assertEqual(self.pair()["findings"][1]["status"], "unknown")
        self.assertIsNone(self.pair()["findings"][1]["suppressed"]["after"])

    def test_observed_change_does_not_hide_unknown_flag(self):
        del self.b["findings"][0]["suppressed"]
        receipt = self.pair()
        self.assertEqual(receipt["summary"]["changed"], 2)
        self.assertEqual(receipt["summary"]["unknown"], 0)
        self.assertEqual(receipt["evidence_gaps"], {"presence": 0, "state": 0, "suppressed": 1})
        self.assertIn("Evidence gaps (rows; may overlap): presence: 0 | state: 0 | suppressed: 1", render(receipt))

    def test_gap_counts_once_per_row_and_field(self):
        for snap in (self.a, self.b):
            snap["findings"][0]["suppressed"] = None
            snap["findings"][0]["state"] = None
        self.assertEqual(self.pair()["evidence_gaps"], {"presence": 0, "state": 1, "suppressed": 1})

    def test_incomplete_preserves_real_change(self):
        self.b["complete"] = False
        self.b["findings"].pop()
        r = self.pair()
        self.assertEqual(r["summary"]["unknown"], 1)
        self.assertEqual(r["summary"]["changed"], 1)
        self.assertEqual(r["findings"][1]["presence"]["after"], "unknown")
        self.assertEqual(r["evidence_gaps"], {"presence": 1, "state": 0, "suppressed": 0})

    def test_complete_absence_and_inverse(self):
        self.b["findings"].pop()
        self.assertEqual(self.pair()["summary"]["removed"], 1)
        self.assertFalse(any(self.pair()["evidence_gaps"].values()))
        self.a, self.b = self.b, self.a
        self.assertEqual(self.pair()["summary"]["added"], 1)

    def test_component_source_id_identity(self):
        extra = dict(self.b["findings"][1], source="OTHER")
        self.b["findings"].append(extra)
        self.assertEqual(self.pair()["summary"]["added"], 1)

    def test_batch_project_must_match(self):
        for key in ["project", "batch"]:
            with self.subTest(key=key):
                self.b = dict(self.a, **{key:'other'})
                with self.assertRaises(Invalid):
                    self.pair()

    def test_reject_ambiguous_rows_and_booleans(self):
        for mut in [lambda d: d["findings"].append(d["findings"][0]),
                    lambda d: d.update(complete="false"),
                    lambda d: d["findings"][0].update(suppressed=1),
                    lambda d: d["findings"][0].update(suppressd=True),
                    lambda d: d["findings"][0].update(state=[])]:
            d = copy.deepcopy(self.a)
            mut(d)
            with self.assertRaises(Invalid):
                snapshot(d)

    def test_adapter_fan_out_unknown_flags(self):
        s = snapshot(adapt(self.raw, "one"))
        self.assertEqual(s.project, "demo-project")
        self.assertFalse(s.complete)
        self.assertEqual(len(s.rows), 2)
        self.assertTrue(all(r == {"state":"not_affected","suppressed":None} for r in s.rows.values()))

    def test_adapter_bad_ref(self):
        self.raw["vulnerabilities"][0]["affects"][0]["ref"]="unknown-component"
        with self.assertRaises(Invalid):
            adapt(self.raw, "one")

    def test_input_ambiguous_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"file.json"
            p.write_text('{"schema":1,"schema":2}')
            with self.assertRaises(Invalid):
                load_json(p)

    def test_exit_known_first(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            p=Path(d)/"after.json"
            self.b["complete"]=False
            p.write_text(json.dumps(self.b))
            flags=["--require-known","--fail-on-change"]
            self.assertEqual(main(["compare",str(EX/"before.json"),str(p),*flags]),3)
            self.assertEqual(main(["compare",str(EX/"before.json"),str(EX/"after.json"),*flags]),1)

    def test_field_specific_gates_keep_the_report_and_distinguish_unknown(self):
        state = "--fail-on-state-change"
        suppression = "--fail-on-suppression-change"
        all_changes = "--fail-on-change"
        require = "--require-known"
        with tempfile.TemporaryDirectory() as d:
            after = Path(d) / "after.json"
            base = [sys.executable, "-m", "vex_receipt", "compare",
                    str(EX / "before.json"), str(after), "--format", "json"]

            def run(*flags):
                return subprocess.run(base + list(flags), cwd=ROOT, capture_output=True, text=True)

            for case in ("suppression", "state", "presence", "unchanged", "incomplete"):
                with self.subTest(case=case):
                    snap = copy.deepcopy(self.a)
                    if case == "suppression":
                        snap["findings"][0]["suppressed"] = True
                        expected = (0, 1, 1, 1, 1)
                    elif case == "state":
                        snap["findings"][0]["state"] = "not_affected"
                        expected = (1, 0, 1, 1, 1)
                    elif case == "presence":
                        snap["findings"].pop()
                        snap["findings"].append(dict(snap["findings"][0], id="NEW"))
                        expected = (0, 0, 0, 1, 0)
                    elif case == "unchanged":
                        expected = (0, 0, 0, 0, 0)
                    else:
                        snap["complete"] = False
                        snap["findings"][0].update(suppressed=None, state="not_affected")
                        expected = (1, 0, 1, 1, 3)
                    after.write_text(json.dumps(snap), encoding="utf-8")
                    plain = run()
                    self.assertEqual(plain.returncode, 0, plain.stderr)
                    for flags, exit_code in zip(
                        ((state,), (suppression,), (state, suppression), (all_changes,),
                         (state, suppression, require)), expected,
                    ):
                        with self.subTest(flags=flags):
                            actual = run(*flags)
                            self.assertEqual(actual.returncode, exit_code, actual.stderr)
                            self.assertEqual(actual.stdout, plain.stdout)
                            self.assertEqual(actual.stderr, "")

    def test_module_real_cli(self):
        cmd=[sys.executable,"-m","vex_receipt","compare",str(EX/"before.json"),str(EX/"after.json"),"--format","json"]
        p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["changed"],2)
        q=subprocess.run(cmd[:4]+["no-such-input",str(EX/"after.json")],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(q.returncode,2)
        self.assertNotIn("Traceback",q.stderr)

    def test_text_receipt_on_strict_legacy_output_keeps_gate_status(self):
        project = "café-📦"
        with tempfile.TemporaryDirectory() as d:
            before, after = (Path(d) / n for n in ("before.json", "after.json"))
            for path, doc in ((before, self.a), (after, self.b)):
                doc["project"] = project
                path.write_text(json.dumps(doc), encoding="utf-8")
            cmd = [sys.executable, "-m", "vex_receipt", "compare", str(before), str(after),
                   "--fail-on-change"]
            for encoding in ("ascii", "cp1252", "utf-8"):
                with self.subTest(encoding=encoding):
                    result = subprocess.run(cmd, cwd=ROOT, capture_output=True,
                                            env=dict(os.environ, PYTHONIOENCODING=encoding + ":strict"))
                    self.assertEqual((result.returncode, result.stderr), (1, b""))
                    expected = render(self.pair()) + "\n"
                    self.assertEqual(result.stdout.decode(encoding).splitlines(),
                                     expected.encode(encoding, "backslashreplace").decode(encoding).splitlines())

    def test_machine_output_preserves_unicode_under_ascii_redirect(self):
        component = "компонент-α"
        self.raw["components"][0]["bom-ref"] = component
        self.raw["vulnerabilities"][0]["affects"][0]["ref"] = component
        env = dict(os.environ, PYTHONIOENCODING="ascii")
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "export.json"
            norm = Path(d) / "normalized.json"
            src.write_text(json.dumps(self.raw, ensure_ascii=False), encoding="utf-8")
            command = [sys.executable, "-m", "vex_receipt"]
            adapted = subprocess.run(command + ["adapt", str(src), "--batch", "review-017"],
                                     cwd=ROOT, env=env, capture_output=True)
            self.assertEqual(adapted.returncode, 0, adapted.stderr)
            self.assertEqual(json.loads(adapted.stdout)["findings"][0]["component"], component)
            norm.write_bytes(adapted.stdout)
            receipt = subprocess.run(command + ["compare", str(norm), str(norm), "--format", "json"],
                                     cwd=ROOT, env=env, capture_output=True)
            self.assertEqual(receipt.returncode, 0, receipt.stderr)
            self.assertIn(component, {row["component"] for row in json.loads(receipt.stdout)["findings"]})


if __name__ == "__main__":
    unittest.main()
