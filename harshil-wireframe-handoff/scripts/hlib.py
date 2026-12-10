"""Shared helpers for harshil-wireframe-handoff scripts. Standard library only; PyYAML used if present."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_yaml_or_json(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml  # type: ignore
    except ImportError as e:
        raise RuntimeError(
            f"{path}: PyYAML not installed and file is not .json. "
            f"Install with 'pip install pyyaml' or save as {path.stem}.json."
        ) from e
    return yaml.safe_load(text)


def as_list(x: Any) -> list:
    return x if isinstance(x, list) else ([] if x is None else [x])


def by_id(items: list, key: str = "id") -> dict:
    return {it[key]: it for it in items if isinstance(it, dict) and key in it}


def internal_roles(spec: dict) -> list[dict]:
    return [r for r in as_list(spec.get("roles")) if r.get("type", "internal") == "internal"]


def entity_by_id(spec: dict, entity_id: str) -> dict | None:
    for e in as_list(spec.get("entities")):
        if e.get("id") == entity_id:
            return e
    return None


def page_by_key(spec: dict, key: str) -> dict | None:
    for p in as_list(spec.get("pages")):
        if p.get("key") == key:
            return p
    return None


# Field type -> (OpenAPI type, format|None). select/multiselect/radio/reference are handled
# specially by the caller (enum / $ref), not through this table.
OPENAPI_TYPE = {
    "text": ("string", None),
    "textarea": ("string", None),
    "richtext": ("string", None),
    "email": ("string", "email"),
    "tel": ("string", None),
    "number": ("number", None),
    "money": ("integer", None),  # minor units, per demo-data-architecture convention
    "date": ("string", "date"),
    "datetime": ("string", "date-time"),
    "time": ("string", "time"),
    "boolean": ("boolean", None),
    "checkbox": ("boolean", None),
    "file": ("string", "binary"),
}

REQUIRES_FIELD = {
    "reason": {"name": "reason", "type": "string"},
    "assignee": {"name": "assigneeId", "type": "string"},
    "attachment": {"name": "attachmentRef", "type": "string"},
    "remarks": {"name": "remarks", "type": "string"},
}
