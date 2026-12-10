#!/usr/bin/env python3
"""Unit + CLI tests for harshil-wireframe-handoff's scripts. Run: python -m unittest discover -s scripts/tests -v

Does not cover assets/tour/tour-engine.ts — that has its own tests, run separately with Node
(see assets/tour/tour-engine.pure.test.ts and tour-engine.browser.test.mjs), because they need
a JS runtime this Python suite does not have.
"""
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


hlib = load_module("hlib", "hlib.py")
demo_script_gen = load_module("demo_script_gen_mod", "demo-script-gen.py")
traceability_gen = load_module("traceability_gen_mod", "traceability-gen.py")
openapi_gen = load_module("openapi_gen_mod", "openapi-gen.py")
tour_steps_gen = load_module("tour_steps_gen_mod", "tour-steps-gen.py")


def fixture_spec() -> dict:
    return hlib.load_yaml_or_json(FIXTURES / "sample-spec.yaml")


class TestHlib(unittest.TestCase):
    def test_as_list(self):
        self.assertEqual(hlib.as_list(None), [])
        self.assertEqual(hlib.as_list([1, 2]), [1, 2])
        self.assertEqual(hlib.as_list("x"), ["x"])

    def test_internal_roles(self):
        spec = fixture_spec()
        ids = {r["id"] for r in hlib.internal_roles(spec)}
        self.assertEqual(ids, {"officer"})  # citizen is type: public

    def test_page_by_key(self):
        spec = fixture_spec()
        self.assertEqual(hlib.page_by_key(spec, "grievances")["label"], "Grievances")
        self.assertIsNone(hlib.page_by_key(spec, "nope"))


class TestDemoScriptGen(unittest.TestCase):
    def test_build_script_officer_scene(self):
        script = demo_script_gen.build_script(fixture_spec())
        officer = next(s for s in script["scenes"] if s["role"] == "officer")
        texts = " | ".join(s["text"] for s in officer["steps"])
        self.assertIn("Log in as", texts)
        self.assertIn("Start review", texts)
        self.assertIn("Dispose", texts)
        self.assertIn("auto-'Auto-escalate'", texts)
        self.assertIn("7 day(s) after enteredState", texts)

    def test_public_scene_generated(self):
        script = demo_script_gen.build_script(fixture_spec())
        self.assertIsNotNone(script["public_scene"])
        texts = " | ".join(s["text"] for s in script["public_scene"]["steps"])
        self.assertIn("Lodge a Grievance", texts)
        self.assertIn("Track Status", texts)

    def test_warns_on_internal_role_with_no_demo_profile(self):
        spec = fixture_spec()
        spec["roles"].append({"id": "supervisor", "label": "Supervisor", "type": "internal"})
        script = demo_script_gen.build_script(spec)
        self.assertTrue(any("supervisor" in w for w in script["warnings"]))

    def test_no_public_pages_warns(self):
        spec = fixture_spec()
        for p in spec["pages"]:
            p.pop("public", None)
        script = demo_script_gen.build_script(spec)
        self.assertIsNone(script["public_scene"])
        self.assertTrue(any("public: true" in w for w in script["warnings"]))

    # Found 2026-12-10 via a live run: fixed upstream in harshil-wireframe-analysis to let a system
    # trigger anchor to a real date/datetime field on the entity, not just createdAt/enteredState.
    # format_trigger should render that field's label, not its raw id, in the demo script's prose.
    def test_format_trigger_resolves_field_anchored_timer_to_its_label(self):
        spec = {
            "entities": [{"id": "loan", "fields": [{"id": "due_date", "label": "Due date", "type": "date"}]}],
        }
        transition = {"after": {"days": 3, "from": "due_date"}}
        self.assertEqual(demo_script_gen.format_trigger(transition, spec, "loan"), "3 day(s) after due date")

    def test_format_trigger_falls_back_to_raw_id_without_spec_context(self):
        transition = {"after": {"days": 3, "from": "due_date"}}
        self.assertEqual(demo_script_gen.format_trigger(transition), "3 day(s) after due_date")

    def test_walk_workflow_path_stops_at_final_state(self):
        wf = {
            "initial": "A",
            "states": {"A": {"kind": "start"}, "B": {"kind": "active"}, "C": {"kind": "final-success"}},
            "transitions": [
                {"id": "t1", "action": "Go B", "from": "A", "to": "B", "roles": ["x"]},
                {"id": "t2", "action": "Go C", "from": "B", "to": "C", "roles": ["x"]},
                {"id": "t3", "action": "Loop", "from": "C", "to": "A", "roles": ["x"]},
            ],
        }
        path, _ = demo_script_gen.walk_workflow_path(wf, "x")
        self.assertEqual([t["id"] for t in path], ["t1", "t2"])  # stops at C, never takes t3


class TestTraceabilityGen(unittest.TestCase):
    def test_fixture_fully_sourced(self):
        m = traceability_gen.build_matrix(fixture_spec())
        self.assertEqual(m["unsourced"], [])
        self.assertEqual(len(m["open_questions"]), 1)
        self.assertEqual(len(m["open_assumptions"]), 1)

    def test_workflow_transitions_not_workflow_itself(self):
        m = traceability_gen.build_matrix(fixture_spec())
        cats = {r["category"] for r in m["rows"]}
        self.assertIn("workflow transitions", cats)
        self.assertNotIn("workflows", cats)

    def test_unsourced_entity_detected(self):
        spec = {"entities": [{"id": "x", "label": "X"}]}  # no source field at all
        m = traceability_gen.build_matrix(spec)
        self.assertEqual(len(m["unsourced"]), 1)

    def test_answered_question_and_confirmed_assumption_are_excluded(self):
        # Found via a live run against a brand-new spec (2026-12-10): a resolved question/assumption
        # was wrongly still listed as "open" because status wasn't filtered.
        spec = {
            "questions": [
                {"id": "Q1", "question": "Still open?", "status": "open"},
                {"id": "Q2", "question": "Answered already", "status": "answered", "answer": "yes"},
            ],
            "assumptions": [
                {"id": "A-1", "text": "Still open", "status": "open"},
                {"id": "A-2", "text": "Confirmed already", "status": "confirmed"},
            ],
        }
        m = traceability_gen.build_matrix(spec)
        self.assertEqual([q["id"] for q in m["open_questions"]], ["Q1"])
        self.assertEqual([a["id"] for a in m["open_assumptions"]], ["A-1"])

    def test_open_question_text_renders(self):
        # Found via the same live run: render_markdown read q.get('text') but a question's field
        # is named 'question' (an assumption's field really is 'text') — rendered blank.
        spec = {"questions": [{"id": "Q1", "question": "Does X need Y?", "status": "open"}]}
        m = traceability_gen.build_matrix(spec)
        md = traceability_gen.render_markdown(m)
        self.assertIn("Does X need Y?", md)

    def test_classify_source(self):
        self.assertEqual(traceability_gen.classify_source(None), "Unsourced")
        self.assertEqual(traceability_gen.classify_source("standard"), "Standard")
        self.assertEqual(traceability_gen.classify_source("A-3"), "Assumption")
        self.assertEqual(traceability_gen.classify_source("RFP-1 §2"), "Addressed")


class TestOpenapiGen(unittest.TestCase):
    def test_fixture_generates_expected_paths_and_schemas(self):
        doc = openapi_gen.build_openapi(fixture_spec())
        self.assertIn("Grievance", doc["components"]["schemas"])
        self.assertIn("Category", doc["components"]["schemas"])
        self.assertIn("/grievances", doc["paths"])
        self.assertIn("/grievances/{id}", doc["paths"])
        self.assertIn("/grievances/{id}/transitions/dispose", doc["paths"])
        self.assertIn("/grievances/{id}/transitions/review", doc["paths"])
        # system-triggered transitions are not client-callable endpoints
        self.assertNotIn("/grievances/{id}/transitions/escalate", doc["paths"])

    def test_dispose_requires_remarks_in_request_body(self):
        doc = openapi_gen.build_openapi(fixture_spec())
        body = doc["paths"]["/grievances/{id}/transitions/dispose"]["post"]["requestBody"]
        self.assertIn("remarks", body["content"]["application/json"]["schema"]["properties"])

    def test_generated_doc_passes_real_validation_when_available(self):
        doc = openapi_gen.build_openapi(fixture_spec())
        ok, messages = openapi_gen.validate_openapi(doc)
        self.assertTrue(ok, messages)

    def test_invalid_doc_fails_validation(self):
        try:
            import openapi_spec_validator  # noqa: F401
        except ImportError:
            self.skipTest("openapi-spec-validator not installed")
        ok, messages = openapi_gen.validate_openapi({"openapi": "3.0.3", "info": {"title": "x"}, "paths": {}})
        self.assertFalse(ok)

    def test_select_field_becomes_enum(self):
        doc = openapi_gen.build_openapi(fixture_spec())
        priority = doc["components"]["schemas"]["Grievance"]["properties"]["priority"]
        self.assertEqual(priority["enum"], ["Low", "Medium", "High"])

    def test_reference_field_becomes_plain_string(self):
        doc = openapi_gen.build_openapi(fixture_spec())
        category_ref = doc["components"]["schemas"]["Grievance"]["properties"]["category"]
        self.assertEqual(category_ref["enum"] if "enum" in category_ref else category_ref["type"], "string")


class TestTourStepsGen(unittest.TestCase):
    def test_officer_steps_in_spec_page_order(self):
        steps = tour_steps_gen.build_steps(fixture_spec())
        ids = [s["id"] for s in steps["officer"]]
        self.assertEqual(ids, ["grievances", "masters"])  # dashboard excluded: no view permission entry

    def test_child_page_excluded(self):
        spec = fixture_spec()
        spec["pages"].append({"key": "grievanceDetail", "label": "Grievance", "parent": "grievances"})
        spec["permissions"]["officer"]["grievanceDetail"] = ["view"]
        steps = tour_steps_gen.build_steps(spec)
        self.assertNotIn("grievanceDetail", [s["id"] for s in steps["officer"]])


class TestCLI(unittest.TestCase):
    def run_cli(self, script: str, args: list[str]) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, text=True)

    def test_demo_script_gen_cli(self):
        r = self.run_cli("demo-script-gen.py", [str(FIXTURES / "sample-spec.yaml"), "--json"])
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertTrue(data["scenes"])

    def test_traceability_gen_cli_exit_code(self):
        r = self.run_cli("traceability-gen.py", [str(FIXTURES / "sample-spec.yaml")])
        self.assertEqual(r.returncode, 0, r.stdout)
        r_strict = self.run_cli("traceability-gen.py", [str(FIXTURES / "sample-spec.yaml"), "--strict"])
        self.assertEqual(r_strict.returncode, 1)  # open question + open assumption remain

    def test_openapi_gen_cli_writes_valid_yaml(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "openapi.yaml"
            r = self.run_cli("openapi-gen.py", [str(FIXTURES / "sample-spec.yaml"), f"--out={out}"])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue(out.exists())
            self.assertIn("openapi: 3.0.3", out.read_text())

    def test_tour_steps_gen_cli(self):
        r = self.run_cli("tour-steps-gen.py", [str(FIXTURES / "sample-spec.yaml"), "--json"])
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertIn("officer", data)

    def test_bad_invocation_exit_codes(self):
        for script in ("demo-script-gen.py", "traceability-gen.py", "openapi-gen.py", "tour-steps-gen.py"):
            r = self.run_cli(script, [])
            self.assertEqual(r.returncode, 2, f"{script} should reject no args with exit 2")

    def test_scripts_compile(self):
        for fname in ("hlib.py", "demo-script-gen.py", "traceability-gen.py", "openapi-gen.py", "tour-steps-gen.py", "validate-skill.py"):
            r = subprocess.run([sys.executable, "-m", "py_compile", str(SCRIPTS / fname)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"{fname}: {r.stderr}")


if __name__ == "__main__":
    unittest.main()
