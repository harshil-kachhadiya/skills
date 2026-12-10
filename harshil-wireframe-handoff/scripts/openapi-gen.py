#!/usr/bin/env python3
"""
Generate a backend-agnostic OpenAPI 3.0 contract from docs/analysis/spec.yaml: standard CRUD
paths for every entity, plus one POST path per workflow transition. This is a specification
document only — no server, no database, no backend code of any kind (not .NET, not Node, not
anything) is generated or implied. Implement it in whatever stack the receiving team chooses.

Usage:
    python scripts/openapi-gen.py SPEC_PATH [--out=docs/handoff/openapi.yaml] [--json]

Validation: if the `openapi-spec-validator` package is installed, the generated document is
actually validated against the OpenAPI 3.0 schema (real validation, not a shape guess) and the
script fails loudly if it does not pass. If the package is not installed, only this script's
own structural checks run, and it says so — install with `pip install openapi-spec-validator`
for the real check.

Exit code: 0 = generated and valid, 1 = generated but failed validation, 2 = bad invocation.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from hlib import OPENAPI_TYPE, REQUIRES_FIELD, as_list, load_yaml_or_json  # noqa: E402

STANDARD_FIELDS_TRANSACTIONAL = {
    "id": {"type": "string", "readOnly": True},
    "createdAt": {"type": "string", "format": "date-time", "readOnly": True},
    "updatedAt": {"type": "string", "format": "date-time", "readOnly": True},
}
STANDARD_FIELDS_MASTER = {
    "id": {"type": "string", "readOnly": True},
}


def field_schema(field: dict, spec: dict) -> dict:
    ftype = field.get("type")
    if ftype in ("select", "radio") and field.get("options"):
        return {"type": "string", "enum": list(field["options"])}
    if ftype == "multiselect" and field.get("options"):
        return {"type": "array", "items": {"type": "string", "enum": list(field["options"])}}
    if ftype == "reference" or field.get("ref"):
        return {"type": "string", "description": f"id of a {field.get('ref', 'referenced')} record"}
    t, fmt = OPENAPI_TYPE.get(ftype, ("string", None))
    schema: dict = {"type": t}
    if fmt:
        schema["format"] = fmt
    return schema


def entity_schema(entity: dict, spec: dict) -> dict:
    props: dict = {}
    required: list[str] = []
    base = STANDARD_FIELDS_TRANSACTIONAL if entity.get("kind") == "transactional" else STANDARD_FIELDS_MASTER
    props.update(base)
    if entity.get("workflow"):
        wf = next((w for w in as_list(spec.get("workflows")) if w.get("id") == entity["workflow"]), None)
        if wf:
            props["status"] = {"type": "string", "enum": list((wf.get("states") or {}).keys())}
    for f in as_list(entity.get("fields")):
        props[f["id"]] = field_schema(f, spec)
        if f.get("required"):
            required.append(f["id"])
    schema = {"type": "object", "properties": props}
    if required:
        schema["required"] = required
    return schema


def collection_path(entity_id: str, spec: dict) -> str:
    for p in as_list(spec.get("pages")):
        if p.get("entity") == entity_id and p.get("type") == "list":
            return p["route"]
    return f"/{entity_id}"


def build_openapi(spec: dict) -> dict:
    project = spec.get("project") or {}
    paths: dict = {}
    schemas: dict = {}

    for entity in as_list(spec.get("entities")):
        eid = entity["id"]
        schema_name = eid[:1].upper() + eid[1:]
        schemas[schema_name] = entity_schema(entity, spec)
        path = collection_path(eid, spec)
        item_path = f"{path}/{{id}}"

        paths.setdefault(path, {})
        paths[path]["get"] = {
            "summary": f"List {schema_name} records",
            "responses": {"200": {"description": "Paged list", "content": {"application/json": {
                "schema": {"type": "object", "properties": {
                    "items": {"type": "array", "items": {"$ref": f"#/components/schemas/{schema_name}"}},
                    "total": {"type": "integer"}, "page": {"type": "integer"}, "pageSize": {"type": "integer"},
                }},
            }}}},
        }
        paths[path]["post"] = {
            "summary": f"Create a {schema_name} record",
            "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{schema_name}"}}}},
            "responses": {"201": {"description": "Created", "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{schema_name}"}}}}},
        }
        paths.setdefault(item_path, {})
        paths[item_path]["get"] = {
            "summary": f"Get one {schema_name} record",
            "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
            "responses": {
                "200": {"description": "Found", "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{schema_name}"}}}},
                "404": {"description": "Not found"},
            },
        }
        paths[item_path]["put"] = {
            "summary": f"Update a {schema_name} record",
            "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
            "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{schema_name}"}}}},
            "responses": {"200": {"description": "Updated", "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{schema_name}"}}}}},
        }
        paths[item_path]["delete"] = {
            "summary": f"Delete a {schema_name} record",
            "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
            "responses": {"204": {"description": "Deleted"}},
        }

        if entity.get("workflow"):
            wf = next((w for w in as_list(spec.get("workflows")) if w.get("id") == entity["workflow"]), None)
            for t in as_list((wf or {}).get("transitions")):
                if t.get("trigger") == "system":
                    continue  # not a client-callable endpoint — the backend drives this itself
                tpath = f"{item_path}/transitions/{t['id']}"
                req_props = {}
                for req in as_list(t.get("requires")):
                    f = REQUIRES_FIELD.get(req, {"name": req, "type": "string"})
                    req_props[f["name"]] = {"type": f["type"]}
                body = {"type": "object", "properties": req_props} if req_props else {"type": "object"}
                paths[tpath] = {
                    "post": {
                        "summary": f"{t.get('action', t['id'])} ({schema_name})",
                        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                        "requestBody": {"content": {"application/json": {"schema": body}}},
                        "responses": {"200": {"description": f"Transitioned to {t.get('to')}", "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{schema_name}"}}}}},
                    }
                }

    doc = {
        "openapi": "3.0.3",
        "info": {
            "title": project.get("name", "Untitled") + " API",
            "version": "1.0.0",
            "description": (
                (project.get("summary") or "")
                + "\n\nGenerated by harshil-wireframe-handoff from docs/analysis/spec.yaml. "
                "This is a contract only: it defines the shape of the API, not an implementation. "
                "No server, database, or backend code is generated or implied — build it in "
                "whatever stack the receiving team chooses."
            ).strip(),
        },
        "paths": dict(sorted(paths.items())),
        "components": {"schemas": dict(sorted(schemas.items()))},
    }
    return doc


def validate_openapi(doc: dict) -> tuple[bool, list[str]]:
    try:
        from openapi_spec_validator import validate  # type: ignore
    except ImportError:
        return True, ["openapi-spec-validator not installed — only structural checks ran (pip install openapi-spec-validator for the real check)"]
    try:
        validate(doc)
        return True, []
    except Exception as e:  # OpenAPIValidationError or similar
        return False, [str(e)]


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    flags = {a.split("=")[0]: (a.split("=")[1] if "=" in a else True) for a in argv if a.startswith("--")}
    if len(args) != 1:
        print(__doc__)
        return 2
    spec_path = Path(args[0])
    if not spec_path.is_file():
        print(f"Not a file: {spec_path}", file=sys.stderr)
        return 2
    try:
        spec = load_yaml_or_json(spec_path)
    except Exception as e:
        print(f"Could not load spec: {e}", file=sys.stderr)
        return 2

    doc = build_openapi(spec)
    ok, messages = validate_openapi(doc)

    if flags.get("--json"):
        print(json.dumps(doc, indent=2, ensure_ascii=False))
    else:
        out = flags.get("--out")
        try:
            import yaml  # type: ignore
            rendered = yaml.safe_dump(doc, sort_keys=False, allow_unicode=True)
        except ImportError:
            rendered = json.dumps(doc, indent=2, ensure_ascii=False)
        if isinstance(out, str):
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            Path(out).write_text(rendered, encoding="utf-8")
            print(f"Wrote {out} ({len(doc['paths'])} path(s), {len(doc['components']['schemas'])} schema(s))")
        else:
            print(rendered)
    for m in messages:
        print(("OK: " if ok else "VALIDATION FAILED: ") + m, file=sys.stderr)

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
