"""
Shared helpers for spec.yaml scripts (validate-spec.py, render-docs.py, diff-spec.py).
Not run directly. Standard library + PyYAML (for .yaml); .json specs need nothing extra.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

SPEC_VERSION = 1

PATTERNS = {"approval-chain", "lifecycle", "case-management", "registry", "scheduling", "mixed"}
TIERS = {"pitch", "full"}
ROLE_TYPES = {"public", "internal", "external-system"}
BASE_SCOPES = {"own", "assigned", "all"}
ENTITY_KINDS = {"transactional", "master", "system"}
FIELD_TYPES = {"text", "textarea", "number", "money", "email", "tel", "date", "datetime", "time", "select",
               "multiselect", "radio", "checkbox", "boolean", "file", "reference", "richtext"}
OPTION_TYPES = {"select", "multiselect", "radio"}
VALIDATION_KEYS = {"min", "max", "minLength", "maxLength", "pattern", "step", "accept", "maxSizeMb"}
STATE_KINDS = {"start", "active", "waiting", "parallel", "final-success", "final-failure"}
FINAL_KINDS = {"final-success", "final-failure"}
TRANSITION_KINDS = {"submit", "forward", "approve", "reject", "return", "resubmit", "escalate", "complete", "reopen", "cancel", "issue"}
# "issue": hand over custody of a physical/tracked item to a requester (asset/equipment checkout, key/card
# issuance, etc.) — distinct from "forward" (route to another handler/approver) and "return" (send back for
# revision/clarification, not "the item physically came back" — that is ordinarily "complete").
REQUIRES = {"reason", "assignee", "attachment", "remarks"}
RECIPIENT_TOKENS = {"requester", "assignee", "owner"}
PAGE_TYPES = {"landing", "guide", "public-form", "public-track", "auth", "dashboard", "list", "detail", "form", "wizard",
              "master", "report", "report-index", "calendar", "board", "grid", "settings", "permissions", "users",
              "cms", "audit", "notifications", "profile", "system"}
PUBLIC_PAGE_TYPES = {"landing", "guide", "public-form", "public-track", "auth", "system"}
ACTIONS = {"view", "add", "edit", "delete"}
EXPORTS = {"xlsx", "pdf", "csv"}
CHANNELS = {"inApp", "email", "sms", "whatsapp"}
QUESTION_STATUS = {"open", "answered", "defaulted"}
ASSUMPTION_STATUS = {"open", "confirmed", "rejected"}
STORY_KEYS = ["what", "why", "problems", "users", "afterSubmit", "receives", "reviews", "decides", "next", "completion", "reports"]
PUBLIC_ROLE = "public"  # reserved pseudo-role: unauthenticated visitor

# Standard capabilities that may use `source: standard` (see references/extraction-method.md §8)
STANDARD_PAGE_TYPES = {"landing", "guide", "auth", "dashboard", "permissions", "users", "audit", "notifications",
                       "profile", "system", "report-index", "settings"}
# Page types expected per tier (missing → warning)
EXPECTED_BY_TIER = {
    "pitch": ["landing", "guide", "dashboard"],
    "full": ["landing", "guide", "auth", "dashboard", "permissions", "users", "audit", "profile", "system", "notifications"],
}

# Relative effort weights per page type, for complexity points (not hours; convert with team velocity).
PAGE_POINTS = {"landing": 8, "guide": 6, "public-form": 3, "public-track": 2, "auth": 3, "dashboard": 4, "list": 3,
               "detail": 3, "form": 3, "wizard": 5, "master": 2, "report": 3, "report-index": 1, "calendar": 5,
               "board": 5, "grid": 4, "settings": 2, "permissions": 4, "users": 2, "cms": 6, "audit": 3,
               "notifications": 2, "profile": 1, "system": 1}
POINTS_PER_TRANSITION = 1
POINTS_PER_PARALLEL_STATE = 3
POINTS_PER_SYSTEM_TRANSITION = 2
POINTS_PER_INTEGRATION = 2
POINTS_PER_EXTRA_ROLE_DASHBOARD = 3  # each internal role after the first gets its own dashboard

PLACEHOLDER = re.compile(r"\b(john doe|jane doe|lorem ipsum|test user|abc company|abc corp|xyz ltd|sample data|demo record|dummy|foo bar)\b|test@test\.com", re.I)
SNAKE = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")
CAMEL = re.compile(r"^[a-z][a-zA-Z0-9]*$")
UPPER = re.compile(r"^[A-Z][A-Z0-9]*(_[A-Z0-9]+)*$")
SOURCE_RE = re.compile(r"^(?P<doc>[A-Za-z0-9_-]+)\s*(§|p\.|page|sec|section|annex|clause|#)\s*\S+", re.I)
ASSUMPTION_RE = re.compile(r"^A-\d+$")


def load_spec(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        raise SystemExit(f"Spec not found: {p}")
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        data = json.loads(text)
    else:
        try:
            import yaml  # type: ignore
        except ImportError:
            raise SystemExit("PyYAML is required for .yaml specs: pip install pyyaml  (or convert the spec to .json)")
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as e:  # type: ignore[attr-defined]
            raise SystemExit(f"YAML syntax error in {p}: {e}")
    if not isinstance(data, dict):
        raise SystemExit(f"{p}: top level must be a mapping")
    return data


def as_list(v: Any) -> list:
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def by_id(items: list, key: str = "id") -> dict[str, dict]:
    return {str(i.get(key)): i for i in as_list(items) if isinstance(i, dict) and i.get(key) is not None}


def internal_roles(spec: dict) -> list[dict]:
    return [r for r in as_list(spec.get("roles")) if isinstance(r, dict) and r.get("type", "internal") == "internal"]


def page_viewers(spec: dict, page_key: str) -> list[str]:
    """Roles with view on a page (directly or through its parent)."""
    pages = by_id(spec.get("pages"), "key")
    page = pages.get(page_key, {})
    key = page.get("parent") or page_key
    if page.get("public") or pages.get(key, {}).get("public"):
        return [PUBLIC_ROLE]
    out = []
    for role, perms in (spec.get("permissions") or {}).items():
        acts = set(as_list((perms or {}).get(key)))
        if acts & ACTIONS:
            out.append(role)
    return out


def complexity(spec: dict) -> dict[str, int]:
    pages = as_list(spec.get("pages"))
    pts = {"pages": sum(PAGE_POINTS.get(p.get("type"), 2) for p in pages if isinstance(p, dict))}
    wf_pts = 0
    for wf in as_list(spec.get("workflows")):
        for t in as_list(wf.get("transitions")):
            wf_pts += POINTS_PER_SYSTEM_TRANSITION if t.get("trigger") == "system" else POINTS_PER_TRANSITION
        wf_pts += POINTS_PER_PARALLEL_STATE * sum(1 for s in (wf.get("states") or {}).values() if (s or {}).get("kind") == "parallel")
    pts["workflows"] = wf_pts
    pts["integrations"] = POINTS_PER_INTEGRATION * len(as_list(spec.get("integrations")))
    pts["roleDashboards"] = POINTS_PER_EXTRA_ROLE_DASHBOARD * max(len(internal_roles(spec)) - 1, 0)
    pts["total"] = sum(pts.values())
    return pts


def stderr(msg: str) -> None:
    print(msg, file=sys.stderr)
