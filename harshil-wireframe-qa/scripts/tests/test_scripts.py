#!/usr/bin/env python3
"""Unit + CLI tests for harshil-wireframe-qa's scripts. Run: python -m unittest discover -s scripts/tests -v"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
FIXTURES = SCRIPTS.parent / "evals" / "fixtures"


def load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)  # type: ignore
    return mod


qalib = load_module("qalib", "qalib.py")
spec_trace = load_module("spec_trace_mod", "spec-trace.py")
a11y_scan = load_module("a11y_scan_mod", "a11y-scan.py")
report_compile = load_module("report_compile_mod", "report-compile.py")


def write(tmp: Path, rel: str, content: str) -> Path:
    p = tmp / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return p


class TestQalib(unittest.TestCase):
    def test_split_top_level_respects_nesting_and_strings(self):
        block = "{ a: {x: 1, y: [1,2]}, b: 'hi, there', c: 3 }"
        segs = qalib.split_top_level(block)
        self.assertEqual(len(segs), 3)

    def test_top_level_entries_keys(self):
        block = "{ officer: {id:'officer'}, citizen: {id:'citizen'} }"
        entries = qalib.top_level_entries(block)
        self.assertEqual(set(entries.keys()), {"officer", "citizen"})

    def test_extract_named_const_block(self):
        text = "export const ROUTES = {\n  a: {path:'/a'},\n  b: {path:'/b'}\n} as const;\nexport const OTHER = {};"
        block = qalib.extract_named_const_block(text, r"\w*ROUTES\w*")
        self.assertIsNotNone(block)
        self.assertEqual(set(qalib.top_level_entries(block).keys()), {"a", "b"})

    def test_quoted_list_items(self):
        self.assertEqual(qalib.quoted_list_items("['view', 'edit']"), ["view", "edit"])


class TestSpecTrace(unittest.TestCase):
    def test_clean_fixture_passes(self):
        findings = spec_trace.trace(
            qalib.load_yaml_or_json(FIXTURES / "sample-spec.yaml"),
            FIXTURES / "clean",
        )
        self.assertEqual({k: v for k, v in findings.items() if v}, {})

    def test_dirty_fixture_catches_every_rule(self):
        findings = spec_trace.trace(
            qalib.load_yaml_or_json(FIXTURES / "sample-spec.yaml"),
            FIXTURES / "dirty",
        )
        for rule in (
            "spec-page-missing-in-build", "build-page-undocumented",
            "spec-role-missing-in-build", "build-role-undocumented",
            "missing-permission-entry", "permission-mismatch", "undocumented-permission-entry",
        ):
            self.assertTrue(findings.get(rule), f"expected {rule} to fire on the dirty fixture")

    def test_missing_config_file_warns_not_crashes(self):
        with tempfile.TemporaryDirectory() as td:
            findings = spec_trace.trace({"roles": [], "pages": [], "permissions": {}}, Path(td))
        self.assertEqual(len(findings["config-file-not-found"]), 3)

    def test_permission_mismatch_isolated(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "config/routes.ts", "export const ROUTES = { grievances: {path:'/g'} } as const;")
            write(root, "config/roles.ts", "export const ROLES = { officer: {id:'officer'} } as const;")
            write(root, "config/permissions.ts", "export const PERMISSIONS = { officer: { grievances: ['view'] } } as const;")
            spec = {
                "roles": [{"id": "officer", "type": "internal"}],
                "pages": [{"key": "grievances"}],
                "permissions": {"officer": {"grievances": ["view", "edit"]}},
            }
            findings = spec_trace.trace(spec, root)
        self.assertIn("permission-mismatch", findings)
        self.assertNotIn("spec-page-missing-in-build", findings)
        self.assertNotIn("spec-role-missing-in-build", findings)


class TestA11yScan(unittest.TestCase):
    def test_clean_fixture_passes(self):
        findings = a11y_scan.scan(FIXTURES / "clean")
        self.assertEqual({k: v for k, v in findings.items() if v}, {})

    def test_dirty_fixture_catches_every_rule(self):
        findings = a11y_scan.scan(FIXTURES / "dirty")
        for rule in a11y_scan.LEVEL:
            self.assertTrue(findings.get(rule), f"expected {rule} to fire on the dirty fixture")

    def _single_file(self, name: str, content: str) -> dict:
        with tempfile.TemporaryDirectory() as td:
            write(Path(td), name, content)
            return a11y_scan.scan(Path(td))

    def test_img_with_alt_is_clean(self):
        findings = self._single_file("app/x/page.tsx", '<img src="a.png" alt="A chart" />')
        self.assertNotIn("img-missing-alt", findings)

    def test_icon_button_with_aria_label_is_clean(self):
        findings = self._single_file(
            "app/x/page.tsx",
            '<button aria-label="Refresh"><Icon name="refresh-cw" /></button>',
        )
        self.assertNotIn("icon-button-no-label", findings)

    def test_icon_button_with_text_is_clean(self):
        findings = self._single_file(
            "app/x/page.tsx",
            '<button><Icon name="refresh-cw" /> Refresh</button>',
        )
        self.assertNotIn("icon-button-no-label", findings)

    def test_div_onclick_with_role_and_tabindex_is_clean(self):
        findings = self._single_file(
            "app/x/page.tsx",
            '<div role="button" tabIndex={0} onClick={go}>Go</div>',
        )
        self.assertNotIn("clickable-div", findings)

    def test_heading_skip_not_flagged_when_in_order(self):
        findings = self._single_file("app/x/page.tsx", "<h1>T</h1><h2>S</h2><h3>Sub</h3>")
        self.assertNotIn("heading-skip", findings)

    def test_heading_skip_flagged_when_going_shallower_then_deeper_ok(self):
        # h1 -> h2 -> h1 -> h2 is legal (new top-level section); only forward *skips* are flagged
        findings = self._single_file("app/x/page.tsx", "<h1>T</h1><h2>S</h2><h1>T2</h1><h2>S2</h2>")
        self.assertNotIn("heading-skip", findings)

    def test_component_file_not_scanned_for_heading_skip(self):
        # heading-skip only applies to app/**/page.tsx files, not ordinary components
        findings = self._single_file("components/Card.tsx", "<h4>Card title</h4>")
        self.assertNotIn("heading-skip", findings)

    def test_test_files_are_skipped(self):
        findings = self._single_file("app/x/page.test.tsx", '<img src="a.png" />')
        self.assertEqual(findings, {})


class TestReportCompile(unittest.TestCase):
    def test_clean_is_ready(self):
        report, ready, blockers = report_compile.build_report({
            "defects": str(FIXTURES / "defects-clean.yaml"),
            "coverage": str(FIXTURES / "coverage-clean.yaml"),
            "expected-roles": "officer,supervisor",
            "project": "Test", "date": "2026-01-01",
        })
        self.assertTrue(ready)
        self.assertEqual(blockers, [])
        self.assertIn("Ready to demo", report)

    def test_dirty_needs_fixes_with_expected_blockers(self):
        report, ready, blockers = report_compile.build_report({
            "defects": str(FIXTURES / "defects-dirty.yaml"),
            "coverage": str(FIXTURES / "coverage-dirty.yaml"),
            "expected-roles": "officer,supervisor",
            "project": "Test", "date": "2026-01-01",
        })
        self.assertFalse(ready)
        joined = " | ".join(blockers)
        self.assertIn("critical", joined)
        self.assertIn("major", joined)
        self.assertIn("supervisor", joined)

    def test_bad_severity_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            bad = write(Path(td), "defects.yaml", """
defects:
  - id: D-1
    title: t
    severity: blocker
    role: officer
    page: p
    repro: r
    expected: e
    actual: a
    status: open
""")
            with self.assertRaises(ValueError):
                report_compile.build_report({
                    "defects": str(bad),
                    "coverage": str(FIXTURES / "coverage-clean.yaml"),
                })

    def test_duplicate_defect_id_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            bad = write(Path(td), "defects.yaml", """
defects:
  - {id: D-1, title: t, severity: minor, role: officer, page: p, repro: r, expected: e, actual: a, status: open}
  - {id: D-1, title: t2, severity: minor, role: officer, page: p, repro: r, expected: e, actual: a, status: open}
""")
            with self.assertRaises(ValueError):
                report_compile.build_report({
                    "defects": str(bad),
                    "coverage": str(FIXTURES / "coverage-clean.yaml"),
                })


class TestCLI(unittest.TestCase):
    def run_cli(self, script: str, args: list[str]) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            capture_output=True, text=True,
        )

    def test_spec_trace_cli_exit_codes(self):
        clean = self.run_cli("spec-trace.py", [str(FIXTURES / "sample-spec.yaml"), str(FIXTURES / "clean")])
        self.assertEqual(clean.returncode, 0, clean.stdout)
        dirty = self.run_cli("spec-trace.py", [str(FIXTURES / "sample-spec.yaml"), str(FIXTURES / "dirty")])
        self.assertEqual(dirty.returncode, 1)

    def test_a11y_scan_cli_json(self):
        result = self.run_cli("a11y-scan.py", [str(FIXTURES / "dirty"), "--json"])
        self.assertEqual(result.returncode, 1)
        data = json.loads(result.stdout)
        self.assertIn("img-missing-alt", data["errors"])

    def test_report_compile_cli_writes_file_and_exit_code(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "report.md"
            result = self.run_cli("report-compile.py", [
                "--defects", str(FIXTURES / "defects-dirty.yaml"),
                "--coverage", str(FIXTURES / "coverage-dirty.yaml"),
                "--out", str(out),
            ])
            self.assertEqual(result.returncode, 1)
            self.assertTrue(out.exists())
            self.assertIn("Needs fixes", out.read_text())

    def test_report_compile_cli_bad_invocation(self):
        result = self.run_cli("report-compile.py", [])
        self.assertEqual(result.returncode, 2)

    def test_scripts_compile(self):
        for fname in ("qalib.py", "spec-trace.py", "a11y-scan.py", "report-compile.py", "validate-skill.py"):
            result = subprocess.run([sys.executable, "-m", "py_compile", str(SCRIPTS / fname)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, f"{fname}: {result.stderr}")


if __name__ == "__main__":
    unittest.main()
