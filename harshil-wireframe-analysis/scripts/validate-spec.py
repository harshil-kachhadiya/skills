#!/usr/bin/env python3
"""
Validate a wireframe project spec (spec.yaml / spec.json) for structure, cross-references,
workflow soundness, traceability and completeness.

Usage:
    python scripts/validate-spec.py SPEC [--json] [--strict]

Exit code: 0 = no errors (and no warnings with --strict), 1 = problems found, 2 = bad invocation.
Read-only. Requires PyYAML for .yaml specs.

What is checked (ERROR unless marked WARN):
  structure      required sections/keys, allowed enum values, id formats, duplicate ids
  references     every role/page/entity/field/workflow/state/master/report reference resolves
  traceability   every role, entity, transition, page, report, notification, integration has a valid
                 source: "<doc id> §x" from `sources`, an existing assumption "A-n", or "standard"
                 (standard only for standard page types)
  workflows      initial state exists; all states reachable; non-final states have an exit;
                 reject/return transitions require a reason; system transitions have `after`;
                 parallel states have approvers + quorum; actors have `edit` on the workflow page
  permissions    every non-public page is viewable by >= 1 role; child pages inherit (WARN if listed);
                 public pages not in the matrix; actions valid
  completeness   tier-expected page types (WARN); every internal role has a dashboard design, a demo
                 profile and >= 1 page; landing story answered; masters used (WARN)
  realism        no placeholder names/text anywhere (John Doe, Lorem ipsum, Test User ...)
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict, deque

import speclib as S


class Result:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def e(self, where: str, msg: str) -> None:
        self.errors.append(f"{where}: {msg}")

    def w(self, where: str, msg: str) -> None:
        self.warnings.append(f"{where}: {msg}")


def check_source(r: Result, where: str, src, ctx: dict, allow_standard: bool = False, required: bool = True) -> None:
    if src in (None, ""):
        if required:
            r.e(where, "missing `source` (document reference, assumption id, or 'standard')")
        return
    s = str(src).strip()
    if s == "standard":
        if not allow_standard:
            r.e(where, "`source: standard` is only allowed for standard page types; cite the document or an assumption")
        return
    if S.ASSUMPTION_RE.match(s):
        if s not in ctx["assumptions"]:
            r.e(where, f"source {s} is not in `assumptions`")
        return
    m = S.SOURCE_RE.match(s)
    if not m:
        r.e(where, f"source '{s}' must look like '<doc id> §4.2' (doc id from `sources`), 'A-3' or 'standard'")
        return
    if m.group("doc") not in ctx["sources"]:
        r.e(where, f"source document '{m.group('doc')}' is not listed in `sources`")


def walk_strings(node, path="spec"):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from walk_strings(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk_strings(v, f"{path}[{i}]")
    elif isinstance(node, str):
        yield path, node


def yaml_boolean_traps(node, path, r: "Result") -> None:
    """YAML 1.1 turns unquoted yes/no/on/off/true/false into booleans, as keys or list items."""
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(k, bool):
                r.e(f"{path}", f"a key was read as boolean {k} (unquoted on/off/yes/no) — quote it or rename it")
            yaml_boolean_traps(v, f"{path}.{k}", r)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            if isinstance(v, bool) and path.endswith(".options"):
                r.e(f"{path}[{i}]", f"option read as boolean {v} — quote it, e.g. \"Yes\"")
            yaml_boolean_traps(v, f"{path}[{i}]", r)


def validate(spec: dict) -> tuple[Result, dict]:
    r = Result()
    L = S.as_list
    yaml_boolean_traps(spec, "spec", r)

    # ---------- top level ----------
    if spec.get("specVersion") != S.SPEC_VERSION:
        r.e("specVersion", f"must be {S.SPEC_VERSION}")
    for key in ("project", "sources", "roles", "entities", "pages", "permissions"):
        if not spec.get(key):
            r.e(key, "section missing or empty")

    project = spec.get("project") or {}
    for k in ("name", "domain", "pattern", "tier", "summary", "problem"):
        if not project.get(k):
            r.e(f"project.{k}", "required")
    if project.get("pattern") and project["pattern"] not in S.PATTERNS:
        r.e("project.pattern", f"'{project['pattern']}' not in {sorted(S.PATTERNS)}")
    tier = project.get("tier") if project.get("tier") in S.TIERS else "full"
    if project.get("tier") and project["tier"] not in S.TIERS:
        r.e("project.tier", f"must be one of {sorted(S.TIERS)}")
    if not L(project.get("languages")):
        r.w("project.languages", "not set; assuming ['en']")

    # ---------- registries ----------
    sources = S.by_id(spec.get("sources"))
    assumptions = S.by_id(spec.get("assumptions"))
    questions = S.by_id(spec.get("questions"))
    roles = S.by_id(spec.get("roles"))
    entities = S.by_id(spec.get("entities"))
    workflows = S.by_id(spec.get("workflows"))
    pages = S.by_id(spec.get("pages"), "key")
    reports = S.by_id(spec.get("reports"))
    ctx = {"sources": sources, "assumptions": assumptions}
    levels = [str(x) for x in L((spec.get("orgUnits") or {}).get("levels"))]

    def dupes(items, key, where):
        c = Counter(str(i.get(key)) for i in L(items) if isinstance(i, dict))
        for k, n in c.items():
            if n > 1:
                r.e(where, f"duplicate {key} '{k}'")
    dupes(spec.get("sources"), "id", "sources")
    dupes(spec.get("roles"), "id", "roles")
    dupes(spec.get("entities"), "id", "entities")
    dupes(spec.get("workflows"), "id", "workflows")
    dupes(spec.get("pages"), "key", "pages")
    dupes(spec.get("pages"), "route", "pages")
    dupes(spec.get("reports"), "id", "reports")
    dupes(spec.get("assumptions"), "id", "assumptions")
    dupes(spec.get("questions"), "id", "questions")

    for sid, s in sources.items():
        if not s.get("title"):
            r.e(f"sources[{sid}]", "title required")

    for aid, a in assumptions.items():
        where = f"assumptions[{aid}]"
        if not S.ASSUMPTION_RE.match(aid):
            r.e(where, "id must look like A-1")
        for k in ("text", "reason", "impact"):
            if not a.get(k):
                r.e(where, f"`{k}` required")
        if a.get("status") not in S.ASSUMPTION_STATUS:
            r.e(where, f"status must be one of {sorted(S.ASSUMPTION_STATUS)}")

    # ---------- roles ----------
    if S.PUBLIC_ROLE in roles:
        r.e("roles", f"'{S.PUBLIC_ROLE}' is reserved for unauthenticated visitors; do not declare it")
    for rid, role in roles.items():
        where = f"roles[{rid}]"
        if not S.SNAKE.match(rid):
            r.e(where, "id must be snake_case")
        if not role.get("label"):
            r.e(where, "label required")
        rtype = role.get("type", "internal")
        if rtype not in S.ROLE_TYPES:
            r.e(where, f"type must be one of {sorted(S.ROLE_TYPES)}")
        scope = role.get("scope")
        if rtype == "internal" and scope not in S.BASE_SCOPES | set(levels):
            r.e(where, f"scope '{scope}' must be own/assigned/all or an orgUnits level {levels}")
        home = role.get("home")
        if rtype != "external-system":
            if not home:
                r.e(where, "home page key required")
            elif home not in pages:
                r.e(where, f"home page '{home}' not in pages")
        check_source(r, where, role.get("source"), ctx)
        if rtype == "internal":
            dash = role.get("dashboard") or {}
            if not L(dash.get("kpis")):
                (r.e if tier == "full" else r.w)(where, "dashboard.kpis empty — every internal role needs its own dashboard design")
            for i, k in enumerate(L(dash.get("kpis"))):
                if not (isinstance(k, dict) and k.get("label") and k.get("definition")):
                    r.e(f"{where}.dashboard.kpis[{i}]", "needs label and definition (how it is computed from records)")
            for i, c in enumerate(L(dash.get("charts"))):
                if not (isinstance(c, dict) and c.get("question") and c.get("type")):
                    r.e(f"{where}.dashboard.charts[{i}]", "needs the business question it answers and a chart type")
    kpi_sets = defaultdict(list)
    for rid, role in roles.items():
        labels = tuple(sorted(str(k.get("label", "")).lower() for k in L((role.get("dashboard") or {}).get("kpis")) if isinstance(k, dict)))
        if labels:
            kpi_sets[labels].append(rid)
    for labels, rids in kpi_sets.items():
        if len(rids) > 1:
            r.w("roles", f"{rids} have identical dashboard KPIs — dashboards must differ per role, or merge the roles")

    # ---------- entities ----------
    for eid, ent in entities.items():
        where = f"entities[{eid}]"
        if not S.SNAKE.match(eid):
            r.e(where, "id must be snake_case")
        if ent.get("kind") not in S.ENTITY_KINDS:
            r.e(where, f"kind must be one of {sorted(S.ENTITY_KINDS)}")
        check_source(r, where, ent.get("source"), ctx)
        fields = L(ent.get("fields"))
        if not fields:
            r.e(where, "fields required")
        fids = Counter(str(f.get("id")) for f in fields if isinstance(f, dict))
        for fid, n in fids.items():
            if n > 1:
                r.e(where, f"duplicate field '{fid}'")
        for f in fields:
            if not isinstance(f, dict):
                r.e(where, "field must be a mapping")
                continue
            fw = f"{where}.fields[{f.get('id')}]"
            if not f.get("id") or not S.SNAKE.match(str(f.get("id"))):
                r.e(fw, "id must be snake_case")
            if not f.get("label"):
                r.e(fw, "label required")
            ftype = f.get("type")
            if ftype not in S.FIELD_TYPES:
                r.e(fw, f"type '{ftype}' not in {sorted(S.FIELD_TYPES)}")
            if ftype in S.OPTION_TYPES and not L(f.get("options")) and not f.get("ref"):
                r.e(fw, f"{ftype} needs `options` (fixed list) or `ref` (master entity)")
            if (ftype == "reference" or f.get("ref")) and f.get("ref") not in entities:
                r.e(fw, f"ref '{f.get('ref')}' is not an entity")
            if f.get("dependsOn") and f["dependsOn"] not in fids:
                r.e(fw, f"dependsOn '{f['dependsOn']}' is not a field of {eid}")
            val = f.get("validation") or {}
            for k in val:
                if k not in S.VALIDATION_KEYS:
                    r.e(fw, f"unknown validation key '{k}'")
            if "pattern" in val:
                try:
                    re.compile(str(val["pattern"]))
                except re.error as ex:
                    r.e(fw, f"pattern does not compile: {ex}")
            for lo, hi in (("min", "max"), ("minLength", "maxLength")):
                if lo in val and hi in val:
                    try:
                        if float(val[lo]) > float(val[hi]):
                            r.e(fw, f"{lo} > {hi}")
                    except (TypeError, ValueError):
                        # dates ("2026-01-01", "today") are compared by the build, not here
                        if lo == "minLength":
                            r.e(fw, "minLength/maxLength must be numbers")
        if ent.get("workflow") and ent["workflow"] not in workflows:
            r.e(where, f"workflow '{ent['workflow']}' not defined")
        for rel in L(ent.get("relations")):
            if not isinstance(rel, dict) or rel.get("to") not in entities:
                r.e(where, f"relation target '{(rel or {}).get('to')}' is not an entity")
            elif rel.get("type") not in {"many-to-one", "one-to-many", "many-to-many", "one-to-one"}:
                r.e(where, f"relation type '{rel.get('type')}' invalid")
    referenced = {f.get("ref") for ent in entities.values() for f in L(ent.get("fields")) if isinstance(f, dict) and f.get("ref")}
    referenced |= {rel.get("to") for ent in entities.values() for rel in L(ent.get("relations")) if isinstance(rel, dict)}
    usable = set(workflows) | set(reports) | {p.get("key") for p in L(spec.get("pages")) if isinstance(p, dict)}
    for eid, ent in entities.items():
        for u in L(ent.get("usedIn")):
            if u not in usable:
                r.e(f"entities[{eid}]", f"usedIn '{u}' is not a workflow, report or page id")
        if ent.get("kind") == "master" and eid not in referenced and not L(ent.get("usedIn")):
            r.w(f"entities[{eid}]", "master is never referenced by a field and has no `usedIn` (rule/config masters: list the workflow or report that uses it) — remove it unless the requirement asks for it")

    # ---------- pages (before permissions/workflows that refer to them) ----------
    for key, p in pages.items():
        where = f"pages[{key}]"
        if not S.CAMEL.match(key):
            r.e(where, "key must be camelCase")
        if p.get("type") not in S.PAGE_TYPES:
            r.e(where, f"type '{p.get('type')}' not in {sorted(S.PAGE_TYPES)}")
        route = str(p.get("route", ""))
        if not route.startswith("/"):
            r.e(where, "route must start with /")
        for k in ("label", "purpose", "module"):
            if not p.get(k):
                r.e(where, f"`{k}` required")
        if p.get("entity") and p["entity"] not in entities:
            r.e(where, f"entity '{p['entity']}' not defined")
        if p.get("workflow") and p["workflow"] not in workflows:
            r.e(where, f"workflow '{p['workflow']}' not defined")
        if p.get("parent") and p["parent"] not in pages:
            r.e(where, f"parent '{p['parent']}' not a page")
        for rel in L(p.get("related")):
            if rel not in pages:
                r.e(where, f"related page '{rel}' not defined")
        if "roles" in p:
            r.w(where, "`roles` on pages is ignored — access comes from `permissions` (or `public: true`)")
        if p.get("public") and p.get("type") not in S.PUBLIC_PAGE_TYPES:
            r.w(where, f"public page of type '{p.get('type')}' — confirm unauthenticated access is intended")
        check_source(r, where, p.get("source"), ctx, allow_standard=p.get("type") in S.STANDARD_PAGE_TYPES)

    present_types = {p.get("type") for p in pages.values()}
    for t in S.EXPECTED_BY_TIER[tier]:
        if t not in present_types:
            r.w("pages", f"no page of type '{t}' (expected for tier '{tier}')")

    # ---------- permissions ----------
    perms = spec.get("permissions") or {}
    if not isinstance(perms, dict):
        r.e("permissions", "must map role → page key → [actions]")
        perms = {}
    for rid, pmap in perms.items():
        where = f"permissions[{rid}]"
        if rid not in roles:
            r.e(where, "role not defined")
            continue
        if roles[rid].get("type") == "public":
            r.e(where, "public roles get access through `public: true` pages, not the matrix")
        for pk, acts in (pmap or {}).items():
            pw = f"{where}.{pk}"
            if pk not in pages:
                r.e(pw, "page key not defined")
                continue
            if pages[pk].get("public"):
                r.e(pw, "public page must not appear in the matrix")
            if pages[pk].get("parent"):
                r.w(pw, f"child page inherits from '{pages[pk]['parent']}'; remove it from the matrix")
            acts = L(acts)
            bad = [a for a in acts if a not in S.ACTIONS]
            if bad:
                r.e(pw, f"invalid actions {bad}")
            if acts and "view" not in acts:
                r.e(pw, "add/edit/delete require view — add 'view'")
    for key, p in pages.items():
        if p.get("public") or p.get("type") == "system":
            continue
        if not S.page_viewers(spec, key):
            r.e(f"pages[{key}]", "no role can view this page (add it to `permissions` or mark `public: true`)")
    for rid, role in roles.items():
        if role.get("type") == "internal":
            if not any(a for a in (perms.get(rid) or {}).values()):
                r.e(f"roles[{rid}]", "has no page permissions")
            home = role.get("home")
            if home in pages and rid not in S.page_viewers(spec, home) and not pages[home].get("public"):
                r.e(f"roles[{rid}]", f"cannot view its own home page '{home}'")

    # ---------- workflows ----------
    recipients_ok = set(roles) | S.RECIPIENT_TOKENS
    for wid, wf in workflows.items():
        where = f"workflows[{wid}]"
        if not S.SNAKE.match(wid):
            r.e(where, "id must be snake_case")
        if wf.get("entity") not in entities:
            r.e(where, f"entity '{wf.get('entity')}' not defined")
        if wf.get("pageKey") not in pages:
            r.e(where, f"pageKey '{wf.get('pageKey')}' not a page")
        states = wf.get("states") or {}
        if not isinstance(states, dict) or not states:
            r.e(where, "states required (mapping STATE_KEY → {label, kind, ...})")
            continue
        initial = wf.get("initial")
        if initial not in states:
            r.e(where, f"initial '{initial}' not in states")
        for sk, st in states.items():
            sw = f"{where}.states[{sk}]"
            st = st or {}
            if not S.UPPER.match(str(sk)):
                r.e(sw, "state key must be UPPER_SNAKE_CASE")
            if not st.get("label"):
                r.e(sw, "label required")
            if st.get("kind") not in S.STATE_KINDS:
                r.e(sw, f"kind must be one of {sorted(S.STATE_KINDS)}")
            if st.get("owner") and st["owner"] not in roles:
                r.e(sw, f"owner '{st['owner']}' not a role")
            if st.get("kind") not in S.FINAL_KINDS and not st.get("owner") and st.get("kind") != "parallel":
                r.w(sw, "non-final state has no owner role (who must act?)")
            if st.get("kind") == "parallel":
                par = st.get("parallel") or {}
                appr = L(par.get("approvers"))
                if len(appr) < 2:
                    r.e(sw, "parallel state needs >= 2 approvers")
                for a in appr:
                    if a not in roles:
                        r.e(sw, f"approver '{a}' not a role")
                q = par.get("quorum")
                if not (q in ("all", "any") or (isinstance(q, int) and 1 <= q <= len(appr))):
                    r.e(sw, "quorum must be all, any or a number <= approvers")
        if not any((st or {}).get("kind") in S.FINAL_KINDS for st in states.values()):
            r.e(where, "no final state (final-success / final-failure)")

        graph = defaultdict(set)
        tids = Counter()
        for t in L(wf.get("transitions")):
            tid = t.get("id")
            tids[tid] += 1
            tw = f"{where}.transitions[{tid}]"
            if not tid or not S.SNAKE.match(str(tid)):
                r.e(tw, "id must be snake_case")
            froms = L(t.get("from"))
            if not froms:
                r.e(tw, "`from` required")
            for fs in froms:
                if fs not in states:
                    r.e(tw, f"from '{fs}' not a state")
            if t.get("to") not in states:
                r.e(tw, f"to '{t.get('to')}' not a state")
            for fs in froms:
                if fs in states and t.get("to") in states:
                    graph[fs].add(t["to"])
            kind = t.get("kind")
            if kind not in S.TRANSITION_KINDS:
                r.e(tw, f"kind '{kind}' not in {sorted(S.TRANSITION_KINDS)}")
            if not t.get("action"):
                r.e(tw, "action (button label) required")
            system = t.get("trigger") == "system"
            if system:
                has_after = isinstance(t.get("after"), dict) and t["after"].get("days")
                on = str(t.get("when") or "")
                if not has_after and not on:
                    r.e(tw, "system transition needs a trigger: after: { days: N } (time) or when: \"<event>\" (event)")
                if has_after:
                    anchor = t["after"].get("from", "createdAt")
                    if anchor not in ("createdAt", "enteredState"):
                        wf_entity = entities.get(wf.get("entity")) or {}
                        ent_fields = {f.get("id"): f for f in L(wf_entity.get("fields"))}
                        fdef = ent_fields.get(anchor)
                        if not fdef:
                            r.e(tw, f"after.from '{anchor}' must be createdAt, enteredState, or a date/datetime field on entity '{wf.get('entity')}'")
                        elif fdef.get("type") not in ("date", "datetime"):
                            r.e(tw, f"after.from '{anchor}' is a '{fdef.get('type')}' field — must be date or datetime to anchor a timer")
                if on and "." in on and " " not in on:
                    ewf, etr = on.split(".", 1)
                    if ewf not in workflows or etr not in {x.get("id") for x in L(workflows[ewf].get("transitions"))}:
                        r.e(tw, f"when '{on}' does not name an existing <workflow>.<transition>")
                if L(t.get("roles")):
                    r.e(tw, "system transitions have no roles (remove `roles` or the trigger)")
            else:
                if not L(t.get("roles")):
                    r.e(tw, "roles required for user transitions")
            for ro in L(t.get("roles")):
                if ro not in roles and ro != S.PUBLIC_ROLE:
                    r.e(tw, f"role '{ro}' not defined")
                elif ro != S.PUBLIC_ROLE and roles[ro].get("type") == "internal" and wf.get("pageKey") in pages:
                    acts = S.as_list((perms.get(ro) or {}).get(wf["pageKey"]))
                    if "edit" not in acts:
                        r.e(tw, f"role '{ro}' lacks 'edit' on '{wf['pageKey']}' — its action button would never show")
            for q in L(t.get("requires")):
                if q not in S.REQUIRES:
                    r.e(tw, f"requires '{q}' not in {sorted(S.REQUIRES)}")
            if kind in ("reject", "return") and "reason" not in L(t.get("requires")):
                r.e(tw, f"{kind} transitions must require a reason")
            for n in L(t.get("notify")):
                if n not in recipients_ok:
                    r.e(tw, f"notify '{n}' must be a role or one of {sorted(S.RECIPIENT_TOKENS)}")
            check_source(r, tw, t.get("source"), ctx)
        for tid, n in tids.items():
            if n > 1:
                r.e(where, f"duplicate transition id '{tid}'")
        # reachability and exits
        if initial in states:
            seen, dq = {initial}, deque([initial])
            while dq:
                for nxt in graph[dq.popleft()]:
                    if nxt not in seen:
                        seen.add(nxt)
                        dq.append(nxt)
            for sk in states:
                if sk not in seen:
                    r.e(f"{where}.states[{sk}]", "unreachable from the initial state")
        for sk, st in states.items():
            if (st or {}).get("kind") not in S.FINAL_KINDS and not graph[sk]:
                r.e(f"{where}.states[{sk}]", "non-final state has no outgoing transition (dead end)")
            if (st or {}).get("kind") == "parallel":
                kinds = {t.get("kind") for t in L(wf.get("transitions")) if sk in L(t.get("from"))}
                if "approve" not in kinds or "reject" not in kinds and "return" not in kinds:
                    r.w(f"{where}.states[{sk}]", "parallel state should exit by approve (on quorum) and reject/return")
        approve_states = {fs for t in L(wf.get("transitions")) if t.get("kind") == "approve" for fs in L(t.get("from"))}
        for sk in approve_states:
            kinds = {t.get("kind") for t in L(wf.get("transitions")) if sk in L(t.get("from"))}
            if not kinds & {"reject", "return"}:
                blocked = any(wid in L(q.get("blocks")) for q in questions.values())
                if not blocked:
                    r.w(f"{where}.states[{sk}]", "can be approved but not rejected/returned — confirm with a question if the document is silent")
    for ent in entities.values():
        if ent.get("kind") == "transactional" and not ent.get("workflow") and spec.get("project", {}).get("pattern") in ("approval-chain", "case-management", "lifecycle"):
            r.w(f"entities[{ent.get('id')}]", "transactional entity without a workflow — is its lifecycle missing?")

    # ---------- reports ----------
    for rid, rep in reports.items():
        where = f"reports[{rid}]"
        pk = rep.get("pageKey")
        if pk not in pages:
            r.e(where, f"pageKey '{pk}' not a page")
        elif pages[pk].get("type") != "report":
            r.e(where, f"page '{pk}' must have type report")
        for k in ("title", "question"):
            if not rep.get(k):
                r.e(where, f"`{k}` required")
        if not L(rep.get("measures")):
            r.e(where, "measures required")
        for a in L(rep.get("audience")):
            if a not in roles:
                r.e(where, f"audience '{a}' not a role")
            elif pk in pages and a not in S.page_viewers(spec, pk):
                r.e(where, f"audience '{a}' has no view permission on '{pk}'")
        for x in L(rep.get("exports")):
            if x not in S.EXPORTS:
                r.e(where, f"export '{x}' not in {sorted(S.EXPORTS)}")
        check_source(r, where, rep.get("source"), ctx)
    for key, p in pages.items():
        if p.get("type") == "report" and key not in {x.get("pageKey") for x in reports.values()}:
            r.w(f"pages[{key}]", "report page has no entry in `reports`")

    # ---------- notifications / integrations ----------
    for i, n in enumerate(L(spec.get("notifications"))):
        where = f"notifications[{n.get('id', i)}]"
        ev = str(n.get("event", ""))
        if not ev:
            r.e(where, "event required")
        elif "." in ev:
            wid, tid = ev.split(".", 1)
            if wid in workflows and tid not in {t.get("id") for t in L(workflows[wid].get("transitions"))}:
                r.e(where, f"event '{ev}': transition '{tid}' not in workflow '{wid}'")
            elif wid not in workflows:
                r.w(where, f"event '{ev}' does not match a workflow transition (ok for non-workflow events)")
        for rc in L(n.get("recipients")):
            if rc not in recipients_ok:
                r.e(where, f"recipient '{rc}' must be a role or {sorted(S.RECIPIENT_TOKENS)}")
        for c in L(n.get("channels")):
            if c not in S.CHANNELS:
                r.e(where, f"channel '{c}' not in {sorted(S.CHANNELS)}")
        check_source(r, where, n.get("source"), ctx)
    for i, it in enumerate(L(spec.get("integrations"))):
        where = f"integrations[{it.get('id', i)}]"
        for k in ("system", "purpose", "simulation"):
            if not it.get(k):
                r.e(where, f"`{k}` required (how is it simulated in the wireframe?)")
        check_source(r, where, it.get("source"), ctx)

    # ---------- story ----------
    story = spec.get("story") or {}
    missing = [k for k in S.STORY_KEYS if not story.get(k)]
    if missing:
        (r.e if tier == "full" else r.w)("story", f"landing story unanswered: {missing}")

    # ---------- demo profiles ----------
    prof_roles = Counter()
    for i, dp in enumerate(L(spec.get("demoProfiles"))):
        where = f"demoProfiles[{dp.get('id', i)}]"
        if dp.get("role") not in roles:
            r.e(where, f"role '{dp.get('role')}' not defined")
        prof_roles[dp.get("role")] += 1
        for k in ("name", "story"):
            if not dp.get(k):
                r.e(where, f"`{k}` required")
    for rid, role in roles.items():
        if role.get("type") == "internal" and not prof_roles[rid]:
            r.e(f"roles[{rid}]", "no demo profile")

    # ---------- questions ----------
    all_ids = set(roles) | set(entities) | set(workflows) | set(pages) | set(reports)
    for qid, q in questions.items():
        where = f"questions[{qid}]"
        if not re.match(r"^Q\d+$", qid):
            r.e(where, "id must look like Q1")
        if not q.get("question") or not q.get("default"):
            r.e(where, "question and proposed default required")
        if q.get("status") not in S.QUESTION_STATUS:
            r.e(where, f"status must be one of {sorted(S.QUESTION_STATUS)}")
        if q.get("status") == "answered" and not q.get("answer"):
            r.e(where, "answered question needs `answer`")
        for b in L(q.get("blocks")):
            if b not in all_ids:
                r.e(where, f"blocks '{b}' is not a role/entity/workflow/page/report id")

    # ---------- realism ----------
    for path, s in walk_strings(spec):
        m = S.PLACEHOLDER.search(s)
        if m:
            r.e(path, f"placeholder text '{m.group(0)}' — use realistic domain data")

    stats = {
        "roles": len(roles), "internalRoles": len(S.internal_roles(spec)), "entities": len(entities),
        "masters": sum(1 for e in entities.values() if e.get("kind") == "master"), "workflows": len(workflows),
        "transitions": sum(len(L(w.get("transitions"))) for w in workflows.values()), "pages": len(pages),
        "reports": len(reports), "openQuestions": sum(1 for q in questions.values() if q.get("status") == "open"),
        "openAssumptions": sum(1 for a in assumptions.values() if a.get("status") == "open"),
        "complexityPoints": S.complexity(spec)["total"],
    }
    return r, stats


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    spec = S.load_spec(args[0])
    res, stats = validate(spec)
    if "--json" in argv:
        print(json.dumps({"errors": res.errors, "warnings": res.warnings, "stats": stats}, indent=2, ensure_ascii=False))
    else:
        for m in res.errors:
            print(f"ERROR  {m}")
        for m in res.warnings:
            print(f"WARN   {m}")
        print("\nStats: " + ", ".join(f"{k}={v}" for k, v in stats.items()))
        print(f"Result: {len(res.errors)} error(s), {len(res.warnings)} warning(s)")
    if res.errors or ("--strict" in argv and res.warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
