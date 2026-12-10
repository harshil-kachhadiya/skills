"""
Tests for validate-spec.py, render-docs.py and diff-spec.py.
Run from the skill folder:  python -m unittest discover -s scripts/tests -v
Each negative test mutates the worked example so exactly one rule is broken.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

SKILL = Path(__file__).resolve().parents[2]
SCRIPTS = SKILL / "scripts"
EXAMPLE = SKILL / "examples" / "healthcare-grievance.spec.yaml"
sys.path.insert(0, str(SCRIPTS))

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("validate_spec", SCRIPTS / "validate-spec.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)  # type: ignore[union-attr]


def base() -> dict:
    return yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))


def wf(spec):
    return spec["workflows"][0]


def tr(spec, tid):
    return next(t for t in wf(spec)["transitions"] if t["id"] == tid)


def role(spec, rid):
    return next(r for r in spec["roles"] if r["id"] == rid)


def page(spec, key):
    return next(p for p in spec["pages"] if p["key"] == key)


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=SKILL)


class ValidateSpec(unittest.TestCase):
    def errors(self, spec):
        res, _ = V.validate(spec)
        return "\n".join(res.errors), "\n".join(res.warnings)

    def assertError(self, spec, needle):
        errs, _ = self.errors(spec)
        self.assertIn(needle, errs, f"expected error containing {needle!r}; got:\n{errs or '(no errors)'}")

    def test_example_is_clean(self):
        errs, warns = self.errors(base())
        self.assertEqual(errs, "")
        self.assertEqual(warns, "")

    def test_unknown_role_in_transition(self):
        s = base(); tr(s, "forward")["roles"] = ["chief_officer"]
        self.assertError(s, "role 'chief_officer' not defined")

    def test_reject_requires_reason(self):
        s = base()
        wf(s)["states"]["REJECTED"] = {"label": "Rejected", "kind": "final-failure", "description": "Not admissible"}
        wf(s)["transitions"].append({"id": "reject", "from": "SUBMITTED", "to": "REJECTED", "action": "Reject", "kind": "reject", "roles": ["grievance_officer"], "source": "A-1"})
        self.assertError(s, "reject transitions must require a reason")

    def test_unreachable_state(self):
        s = base(); wf(s)["states"]["ON_HOLD"] = {"label": "On hold", "kind": "waiting", "owner": "grievance_officer", "description": "x"}
        wf(s)["transitions"].append({"id": "release", "from": "ON_HOLD", "to": "FORWARDED", "action": "Release", "kind": "forward", "roles": ["grievance_officer"], "source": "A-1"})
        self.assertError(s, "unreachable from the initial state")

    def test_dead_end_state(self):
        s = base(); wf(s)["transitions"] = [t for t in wf(s)["transitions"] if t["id"] != "direct_action"]
        self.assertError(s, "states[ESCALATED]: non-final state has no outgoing transition")

    def test_source_must_cite_known_document(self):
        s = base(); tr(s, "forward")["source"] = "RFP §3.1"
        self.assertError(s, "source document 'RFP' is not listed in `sources`")

    def test_standard_source_only_for_standard_pages(self):
        s = base(); page(s, "grievances")["source"] = "standard"
        self.assertError(s, "only allowed for standard page types")

    def test_unknown_assumption(self):
        s = base(); tr(s, "forward")["source"] = "A-99"
        self.assertError(s, "source A-99 is not in `assumptions`")

    def test_placeholder_data(self):
        s = base(); s["demoProfiles"][0]["name"] = "John Doe"
        self.assertError(s, "placeholder text 'John Doe'")

    def test_page_without_viewers(self):
        s = base(); del s["permissions"]["state_admin"]["audit"]; del s["permissions"]["state_monitoring_cell"]["audit"]
        self.assertError(s, "pages[audit]: no role can view this page")

    def test_actor_needs_edit_on_workflow_page(self):
        s = base(); s["permissions"]["department_head"]["grievances"] = ["view"]
        self.assertError(s, "role 'department_head' lacks 'edit' on 'grievances'")

    def test_bad_regex(self):
        s = base(); s["entities"][0]["fields"][1]["validation"]["pattern"] = "[6-9"
        self.assertError(s, "pattern does not compile")

    def test_parallel_quorum(self):
        s = base()
        wf(s)["states"]["FORWARDED"] = {"label": "Joint review", "kind": "parallel", "description": "x",
                                        "parallel": {"approvers": ["department_head", "grievance_officer"], "quorum": 5}}
        self.assertError(s, "quorum must be all, any or a number")

    def test_internal_role_needs_demo_profile(self):
        s = base(); s["demoProfiles"] = [d for d in s["demoProfiles"] if d["role"] != "department_head"]
        self.assertError(s, "roles[department_head]: no demo profile")

    def test_public_page_not_in_matrix(self):
        s = base(); s["permissions"]["grievance_officer"]["landing"] = ["view"]
        self.assertError(s, "public page must not appear in the matrix")

    def test_role_id_format(self):
        s = base(); role(s, "state_admin")["id"] = "StateAdmin"
        self.assertError(s, "id must be snake_case")

    def test_system_transition_needs_after(self):
        s = base(); del tr(s, "escalate")["after"]
        self.assertError(s, "system transition needs a trigger")

    def test_event_trigger_must_exist(self):
        s = base(); t = tr(s, "auto_close"); del t["after"]; t["when"] = "grievance_flow.no_such_step"
        self.assertError(s, "does not name an existing <workflow>.<transition>")

    def test_event_trigger_accepted(self):
        s = base(); t = tr(s, "auto_close"); del t["after"]; t["when"] = "complainant does not respond"
        errs, _ = self.errors(s)
        self.assertEqual(errs, "")

    def test_system_transition_has_no_roles(self):
        s = base(); tr(s, "escalate")["roles"] = ["grievance_officer"]
        self.assertError(s, "system transitions have no roles")

    # Found 2026-12-10 via a live run on a brand-new spec (equipment checkout): the only anchors
    # accepted for a time-based system trigger were createdAt/enteredState, so a requirement phrased
    # as "N days after its due date" (a stored field, not record creation or state entry) had no
    # correct way to be expressed and had to be mis-approximated as enteredState.
    def test_after_from_accepts_a_date_field_on_the_entity(self):
        s = base(); tr(s, "escalate")["after"]["from"] = "incident_date"  # a real `type: date` field on `grievance`
        errs, _ = self.errors(s)
        self.assertEqual(errs, "")

    def test_after_from_rejects_unknown_field(self):
        s = base(); tr(s, "escalate")["after"]["from"] = "no_such_field"
        self.assertError(s, "after.from 'no_such_field' must be createdAt, enteredState, or a date/datetime field")

    def test_after_from_rejects_non_date_field(self):
        s = base(); tr(s, "escalate")["after"]["from"] = "complainant_name"  # type: text, not date/datetime
        self.assertError(s, "is a 'text' field — must be date or datetime to anchor a timer")

    # Found in the same live run: the transition `kind` enum had no verb for handing over custody of a
    # tracked item (equipment checkout, key/card issuance) — every option was a misfit (forward implies
    # routing to another handler, return already means "sent back for revision").
    def test_issue_kind_is_accepted(self):
        s = base(); tr(s, "forward")["kind"] = "issue"
        errs, _ = self.errors(s)
        self.assertEqual(errs, "")

    def test_issue_kind_does_not_require_a_reason(self):
        s = base(); tr(s, "forward")["kind"] = "issue"; tr(s, "forward")["requires"] = []
        errs, _ = self.errors(s)
        self.assertEqual(errs, "")

    def test_yaml_boolean_option_trap(self):
        s = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8").replace("options: [Self, Parent,", "options: [Yes, No, Parent,"))
        self.assertError(s, "option read as boolean True")

    def test_used_in_must_exist(self):
        s = base(); s["entities"][1]["usedIn"] = ["no_such_workflow"]
        self.assertError(s, "usedIn 'no_such_workflow' is not a workflow")

    def test_add_without_view(self):
        s = base(); s["permissions"]["state_admin"]["users"] = ["add", "edit"]
        self.assertError(s, "add/edit/delete require view")

    def test_reference_to_unknown_entity(self):
        s = base(); s["entities"][0]["fields"][4]["ref"] = "taluka"
        self.assertError(s, "ref 'taluka' is not an entity")

    def test_identical_dashboards_warn(self):
        s = base(); role(s, "department_head")["dashboard"] = copy.deepcopy(role(s, "grievance_officer")["dashboard"])
        _, warns = self.errors(s)
        self.assertIn("identical dashboard KPIs", warns)

    def test_full_tier_needs_story(self):
        s = base(); del s["story"]["decides"]
        self.assertError(s, "landing story unanswered: ['decides']")

    def test_pitch_tier_relaxes_story_to_warning(self):
        s = base(); s["project"]["tier"] = "pitch"; del s["story"]["decides"]
        errs, warns = self.errors(s)
        self.assertNotIn("landing story", errs)
        self.assertIn("landing story", warns)


class Examples(unittest.TestCase):
    def test_all_examples_validate_strict(self):
        for ex in sorted((SKILL / "examples").glob("*.spec.yaml")):
            with self.subTest(example=ex.name):
                out = run(SCRIPTS / "validate-spec.py", ex, "--strict")
                self.assertEqual(out.returncode, 0, out.stdout)

    def test_examples_cover_distinct_patterns(self):
        patterns = {yaml.safe_load(ex.read_text(encoding="utf-8"))["project"]["pattern"] for ex in (SKILL / "examples").glob("*.spec.yaml")}
        self.assertGreaterEqual(len(patterns), 3)


class Cli(unittest.TestCase):
    def test_validate_exit_codes(self):
        self.assertEqual(run(SCRIPTS / "validate-spec.py", EXAMPLE).returncode, 0)
        self.assertEqual(run(SCRIPTS / "validate-spec.py").returncode, 2)
        with tempfile.TemporaryDirectory() as d:
            s = base(); s["roles"][1]["home"] = "nowhere"
            p = Path(d) / "bad.yaml"; p.write_text(yaml.safe_dump(s, allow_unicode=True), encoding="utf-8")
            self.assertEqual(run(SCRIPTS / "validate-spec.py", p).returncode, 1)

    def test_json_spec_supported(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "spec.json"; p.write_text(json.dumps(base(), ensure_ascii=False), encoding="utf-8")
            out = run(SCRIPTS / "validate-spec.py", p, "--json")
            self.assertEqual(out.returncode, 0, out.stdout)
            self.assertEqual(json.loads(out.stdout)["errors"], [])

    def test_render_writes_all_docs(self):
        with tempfile.TemporaryDirectory() as d:
            out = run(SCRIPTS / "render-docs.py", EXAMPLE, "--out", d, "--summary")
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
            names = sorted(p.name for p in Path(d).iterdir())
            self.assertEqual(len(names), 9)
            wfdoc = (Path(d) / "04-workflow-inventory.md").read_text(encoding="utf-8")
            self.assertIn("stateDiagram-v2", wfdoc)
            self.assertIn("ESCALATED --> FORWARDED", wfdoc)
            self.assertIn("Complexity points", out.stdout)

    def test_render_refuses_invalid_spec(self):
        with tempfile.TemporaryDirectory() as d:
            s = base(); s["workflows"][0]["initial"] = "DRAFT"
            p = Path(d) / "bad.yaml"; p.write_text(yaml.safe_dump(s, allow_unicode=True), encoding="utf-8")
            out = run(SCRIPTS / "render-docs.py", p, "--out", Path(d) / "docs")
            self.assertEqual(out.returncode, 1)
            self.assertFalse((Path(d) / "docs").exists())

    def test_diff_reports_impact(self):
        with tempfile.TemporaryDirectory() as d:
            s = base()
            s["roles"].append({"id": "hospital_superintendent", "label": "Hospital Superintendent", "type": "internal", "scope": "hospital", "home": "dashboard",
                               "description": "Oversees the hospital", "source": "A-1",
                               "dashboard": {"kpis": [{"label": "Hospital open grievances", "definition": "open in hospital"}]}})
            tr(s, "forward")["requires"] = ["assignee"]
            s["entities"][0]["fields"].append({"id": "ward", "label": "Ward", "type": "text"})
            p = Path(d) / "new.yaml"; p.write_text(yaml.safe_dump(s, allow_unicode=True), encoding="utf-8")
            out = run(SCRIPTS / "diff-spec.py", EXAMPLE, p, "--json")
            self.assertEqual(out.returncode, 0, out.stderr)
            data = json.loads(out.stdout)
            self.assertEqual(data["roles"]["added"], ["hospital_superintendent"])
            self.assertEqual(data["workflowDetail"]["grievance_flow"]["transitions"]["changed"], ["forward"])
            self.assertEqual(data["fields"]["grievance"]["added"], ["ward"])
            joined = "\n".join(data["impact"])
            self.assertIn("New role 'hospital_superintendent'", joined)
            self.assertIn("Alt+Z pools", joined)

    def test_diff_identical(self):
        out = run(SCRIPTS / "diff-spec.py", EXAMPLE, EXAMPLE)
        self.assertIn("No differences", out.stdout)


if __name__ == "__main__":
    unittest.main()
