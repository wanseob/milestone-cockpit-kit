#!/usr/bin/env python3
"""Cockpit data check. Run it before every publish.

Usage:
    python3 docs/cockpit/check.py [path/to/index.html]

With no path it checks <repo root>/docs/cockpit/index.html, from any working directory
inside the repository (the root comes from `git rev-parse --show-toplevel`). Outside a git
checkout it falls back to the index.html next to this script.

Exit code 0 = OK (WARN lines may remain), 1 = at least one ERROR.
It compares with the version committed at HEAD to enforce "never drop a done step", so
commit docs/cockpit/ after every refresh. That comparison is skipped, with a WARN, when the
committed page is still the kit's template (it carries a sample marker) or belongs to another
milestone (a different milestone.title): a new cockpit starts a fresh history.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
DEFAULT_REL = os.path.join("docs", "cockpit", "index.html")
BLOCK = re.compile(r'<script type="application/json" id="cockpit-data">(.*?)</script>', re.S)

# Extend with your own: key prefixes, internal domains, customer names.
FORBIDDEN = [
    r"\b\d{12,}\b",                          # account ids, long numbers
    r"\b(?:\d{1,3}\.){3}\d{1,3}\b",          # IP addresses (also a bare 4-part version: write v1.2.3.4)
    r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b",  # emails (not react@18.2.0: the TLD needs letters)
]

# Markers only the template's fictional sample carries. Each is compared EXACTLY (the
# whole field value), never as a substring, so real data cannot trip it by accident.
# Keep this list identical to the one in prompt (a) of PROMPTS.md.
SAMPLE_MARKERS = [
    ("milestone.kicker", "Sample milestone · fictional data"),
    ("milestone.preparedBy", "Release lead (sample)"),
    ("owners[].id", "sample-launch-team"),
    ("gauges[].label", "Staging env (sample)"),
    ("gauges[].label", "Main branch (sample)"),
]

NODE_STATES = {"ok", "now", "you", "block", ""}
STEP_STATES = {"done", "now", "todo"}
MOVING_STATES = {"done", "now", "you", "block"}
CONFIDENCE = {"done", "medium", "low"}
TONES = {"done", "move", "you", "block", ""}
AUTO = {"steps-done", "nodes-done", "needs-ok", "moving", "stopped"}
ETA_LINE = re.compile(r"est\.|\(low\)|done|your|not estimable|no more items", re.I)


def git(*args, cwd=None):
    try:
        r = subprocess.run(["git", *args], capture_output=True, text=True, cwd=cwd)
    except FileNotFoundError:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def repo_root():
    return git("rev-parse", "--show-toplevel") or git("rev-parse", "--show-toplevel", cwd=HERE)


def target_path():
    if len(sys.argv) > 1:
        return os.path.abspath(sys.argv[1])
    root = repo_root()
    if root:
        return os.path.join(root, DEFAULT_REL)
    beside = os.path.join(HERE, "index.html")
    if os.path.exists(beside):
        return beside
    sys.exit(f"ERROR: not inside a git repository and no index.html next to {HERE}; "
             "pass the page's path as the first argument")


def data_of(html, required=True):
    m = BLOCK.search(html)
    if not m:
        if required:
            sys.exit("ERROR: no cockpit-data block found")
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError as e:
        if required:
            sys.exit(f"ERROR: the cockpit-data block is not valid JSON: {e}")
        return None


def sample_markers_in(data):
    """The template's sample markers present in this data, as (field, value) pairs."""
    ms = data.get("milestone", {})
    found = {
        "milestone.kicker": [ms.get("kicker")],
        "milestone.preparedBy": [ms.get("preparedBy")],
        "owners[].id": [o.get("id") for o in data.get("owners", [])],
        "gauges[].label": [g.get("label") for g in data.get("gauges", [])],
    }
    return [(f, v) for f, v in SAMPLE_MARKERS if v in found[f]]


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


PATH = target_path()
if not os.path.exists(PATH):
    sys.exit(f"ERROR: {PATH} does not exist")
with open(PATH, encoding="utf-8") as fh:
    d = data_of(fh.read())
errs, warns = [], []
ms = d.get("milestone", {})

for s in strings(d):
    for p in FORBIDDEN:
        if re.search(p, s):
            errs.append(f"forbidden pattern {p} in: {s[:70]}")

for field, value in sample_markers_in(d):
    errs.append(f"sample marker left from the template: {field} is \"{value}\"")

owner_ids = {o.get("id") for o in d.get("owners", [])}


def owner_ok(where, oid):
    if oid and oid not in owner_ids:
        errs.append(f"{where}: owner '{oid}' is not an id in owners")


for g in d.get("gauges", []):
    if g.get("tone", "") not in TONES:
        errs.append(f"gauge '{g.get('label')}': unknown tone {g.get('tone')}")
    if "auto" in g and g["auto"] not in AUTO:
        errs.append(f"gauge '{g.get('label')}': unknown auto {g.get('auto')}")
    if "auto" not in g and "value" not in g:
        errs.append(f"gauge '{g.get('label')}': neither auto nor value")

lanes = {l["code"]: l for l in d.get("lanes", [])}
codes, slots, issues = {}, {}, {}
for n in d.get("nodes", []):
    c = n.get("code", "?")
    if c in codes:
        errs.append(f"{c}: duplicate code")
    codes[c] = n
    iss = n.get("issue")
    if iss is None:
        warns.append(f"{c}: no issue number (set \"issue\": N, the board issue this node stands for)")
    elif not isinstance(iss, int) or isinstance(iss, bool) or iss <= 0:
        errs.append(f"{c}: issue must be a positive whole number, not {iss!r}")
    elif iss in issues:
        warns.append(f"{c}: issue #{iss} is also node {issues[iss]}'s issue (one node per top-level issue)")
    else:
        issues[iss] = c
    if n.get("lane") not in lanes:
        errs.append(f"{c}: unknown lane {n.get('lane')}")
    owner_ok(c, n.get("owner"))
    slot = (n.get("lane"), n.get("col"))
    if slot in slots:
        errs.append(f"{c}: shares lane+column with {slots[slot]}")
    slots[slot] = c
    if n.get("state", "") not in NODE_STATES:
        errs.append(f"{c}: unknown state {n.get('state')}")
    if n.get("descoped") and n.get("state", "") != "":
        warns.append(f"{c}: descoped but state is {n.get('state')} (use \"\")")
    for line in n.get("label", "").split("|"):
        if len(line) > 14:
            warns.append(f"{c}: label line over 14 chars: {line}")
    for line in n.get("small", "").split("|"):
        if len(line) > 16:
            warns.append(f"{c}: small line over 16 chars: {line}")
    steps = n.get("steps", [])
    if not steps:
        warns.append(f"{c}: no step list (an issue with no sub-issues gets one step: the issue itself)")
    for st in steps:
        if st.get("state") not in STEP_STATES:
            errs.append(f"{c}: step '{st.get('label')}' has state {st.get('state')}")
        if not st.get("source"):
            errs.append(f"{c}: step '{st.get('label')}' has no source")
    if n.get("state") == "ok" and any(st.get("state") != "done" for st in steps):
        warns.append(f"{c}: marked done but has open steps")

for l in d.get("lanes", []):
    owner_ok(f"lane {l['code']}", l.get("owner"))
    if len(l.get("sub", "")) > 33:
        warns.append(f"lane {l['code']}: sub over 33 chars")
    if len(l.get("eta", [])) != 4:
        warns.append(f"lane {l['code']}: eta should have exactly 4 lines (pad with \"(no more items)\")")
    for e in l.get("eta", []):
        if len(e) > 31:
            warns.append(f"lane {l['code']}: eta line over 31 chars: {e}")
        if not ETA_LINE.search(e):
            warns.append(f"lane {l['code']}: eta line not labelled an estimate: {e}")

graph = {}
for e in d.get("edges", []):
    a, b = codes.get(e.get("from")), codes.get(e.get("to"))
    if not a or not b:
        errs.append(f"edge {e.get('from')} -> {e.get('to')}: unknown node")
    else:
        graph.setdefault(e["from"], []).append(e["to"])
        if e["from"] == e["to"]:
            errs.append(f"edge {e['from']} -> {e['to']}: a step cannot wait on itself")
        elif b.get("col", 0) <= a.get("col", 0):
            errs.append(f"edge {e['from']} -> {e['to']}: points left (columns are dependency order)")
    if not e.get("why"):
        errs.append(f"edge {e.get('from')} -> {e.get('to')}: no why")
    if e.get("kind", "dep") not in {"dep", "queue"}:
        errs.append(f"edge {e.get('from')} -> {e.get('to')}: unknown kind {e.get('kind')}")


def find_cycle():
    """Return one dependency cycle as a list of codes, or None. Iterative, so it never loops."""
    WHITE, GREY, BLACK = 0, 1, 2
    color = {c: WHITE for c in codes}
    for start in codes:
        if color[start] != WHITE:
            continue
        stack = [(start, iter(graph.get(start, [])))]
        path = [start]
        color[start] = GREY
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                color[node] = BLACK
                stack.pop()
                path.pop()
            elif color.get(nxt) == GREY:
                return path[path.index(nxt):] + [nxt]
            elif color.get(nxt) == WHITE:
                color[nxt] = GREY
                stack.append((nxt, iter(graph.get(nxt, []))))
                path.append(nxt)
    return None


cycle = find_cycle()
if cycle:
    errs.append("dependency cycle: " + " -> ".join(cycle) + " (ask the lead which link is wrong)")

for a in d.get("asks", []):
    if a.get("code") and a["code"] not in codes:
        errs.append(f"ask '{a.get('title')}': unknown node {a['code']}")

for r in d.get("eta", []):
    if not re.match(r"(est\.|not estimable yet|DONE )", r.get("eta", "")):
        errs.append(f"eta {r.get('code')}: not worded as an estimate: {r.get('eta')}")
    if r.get("confidence", "") not in CONFIDENCE:
        errs.append(f"eta {r.get('code')}: confidence must be done, medium or low: {r.get('confidence')}")

for r in d.get("moving", []):
    if len(r.get("title", "")) > 70:
        warns.append(f"moving row over 70 chars: {r['title']}")
    if r.get("state") not in MOVING_STATES:
        errs.append(f"moving row '{r.get('title', '')[:40]}': state must be done, now, you or block")
    owners = r.get("owners", [])
    if not isinstance(owners, list):
        errs.append(f"moving row '{r.get('title', '')[:40]}': owners must be a list of owner ids")
    else:
        for oid in owners:
            owner_ok(f"moving row '{r.get('title', '')[:40]}'", oid)
    if r.get("code") and r["code"] not in codes:
        errs.append(f"moving row '{r.get('title', '')[:40]}': unknown node {r['code']}")

# Never drop a done step or a code: compare with the version committed at HEAD.
root = git("rev-parse", "--show-toplevel", cwd=os.path.dirname(PATH))
prev = None
if root:
    rel = os.path.relpath(os.path.realpath(PATH), os.path.realpath(root)).replace(os.sep, "/")
    prev = git("-C", root, "show", f"HEAD:{rel}")
prev_d = data_of(prev, required=False) if prev is not None else None
if prev is None:
    warns.append("no committed version to compare (normal before the first commit; "
                 "commit docs/cockpit/ after every refresh)")
elif prev_d is None:
    warns.append("the committed version has no readable cockpit-data block: drop check skipped")
elif sample_markers_in(prev_d):
    warns.append("the committed version is still the kit's template (sample data): drop check "
                 "skipped; it starts with the next commit")
elif prev_d.get("milestone", {}).get("title") != ms.get("title"):
    warns.append(f"the committed version is another milestone "
                 f"(\"{prev_d.get('milestone', {}).get('title')}\"): drop check skipped; a new "
                 "milestone starts a fresh history (if only the title's wording changed, restore it)")
else:
    for n in prev_d.get("nodes", []):
        new = codes.get(n.get("code"))
        if new is None:
            errs.append(f"{n.get('code')}: removed (codes are never dropped; mark it descoped instead)")
            continue
        # A done step is kept if a done step with the same label is still there, or, after a
        # relabel, one with the same source (issue and PR ids are stable). Each new step
        # matches at most one old step.
        left = [s for s in new.get("steps", []) if s.get("state") == "done"]
        old_done = [s for s in n.get("steps", []) if s.get("state") == "done"]
        missing = []
        for s in old_done:
            hit = next((x for x in left if x.get("label") == s.get("label")), None)
            if hit is not None:
                left.remove(hit)
            else:
                missing.append(s)
        for s in missing:
            hit = next((x for x in left if s.get("source") and x.get("source") == s.get("source")), None)
            if hit is not None:
                left.remove(hit)
            else:
                errs.append(f"{n.get('code')}: done step '{s.get('label')}' was dropped")

for w in warns:
    print("WARN ", w)
for e in errs:
    print("ERROR", e)
live = [n for n in codes.values() if not n.get("descoped")]
steps = [s for n in live for s in n.get("steps", [])]
done = sum(1 for s in steps if s.get("state") == "done")
print(f"{PATH}: {len(lanes)} lanes, {len(codes)} nodes ({len(codes) - len(live)} descoped), "
      f"{len(d.get('edges', []))} edges, {done}/{len(steps)} steps done: {'FAIL' if errs else 'OK'}")
sys.exit(1 if errs else 0)
