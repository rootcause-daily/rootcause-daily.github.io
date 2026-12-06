#!/usr/bin/env python3
"""Validate Ticketdle content packs and (re)build site/packs/index.json.

Usage:
  python3 tools/validate.py            # check packs + index, exit 1 on errors
  python3 tools/validate.py --write    # also regenerate index.json (keeps existing order, appends new packs)

Standard library only, so it runs anywhere (local, CI, Cloud Shell).
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from giveaways import giveaways  # noqa: E402

PACKS = Path(__file__).resolve().parent.parent / "site" / "packs"
ID_RE = re.compile(r"^[a-z0-9_]+$")
CASE_FIELDS = {"dx", "from", "subj", "body", "c", "why", "key", "lesson", "topics", "p1", "accept", "near"}
REQUIRED_CASE = ("dx", "from", "subj", "body", "c", "why")


def check_pack(path):
    errs, warns = [], []
    try:
        p = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        return None, [f"invalid JSON: {e}"], []
    for f in ("id", "title", "blurb", "categories", "actions", "diagnoses", "cases"):
        if f not in p:
            errs.append(f"missing top-level field '{f}'")
    if errs:
        return p, errs, warns
    if p["id"] != path.stem:
        errs.append(f"id '{p['id']}' must match file name '{path.stem}'")

    cats = p["categories"]
    act_ids = []
    for i, a in enumerate(p["actions"]):
        for f in ("id", "label", "group", "default"):
            if not a.get(f):
                errs.append(f"action #{i} missing '{f}'")
        act_ids.append(a.get("id"))
    if len(set(act_ids)) != len(act_ids):
        errs.append("duplicate action ids")
    act_ids = set(act_ids)

    for k, d in p["diagnoses"].items():
        if not ID_RE.match(k):
            errs.append(f"diagnosis id '{k}' should be lowercase_snake")
        if d.get("cat") not in cats:
            errs.append(f"diagnosis '{k}' has unknown category '{d.get('cat')}'")
        if not d.get("name"):
            errs.append(f"diagnosis '{k}' missing name")
        aka = d.get("aka", [])
        if not isinstance(aka, list) or not all(isinstance(a, str) and a.strip() for a in aka):
            errs.append(f"diagnosis '{k}': aka must be a list of non-empty strings")
        elif not aka:
            warns.append(f"diagnosis '{k}' has no 'aka' synonyms (harder to find in search)")
    names = [d.get("name", "").lower() for d in p["diagnoses"].values()]
    if len(set(names)) != len(names):
        errs.append("duplicate diagnosis names")

    used = set()
    subjects = set()
    for i, c in enumerate(p["cases"], 1):
        where = f"case {i} ({c.get('subj', '?')!r})"
        for f in REQUIRED_CASE:
            if f not in c or c[f] in ("", None):
                errs.append(f"{where}: missing '{f}'")
        for f in c:
            if f not in CASE_FIELDS:
                warns.append(f"{where}: unknown field '{f}' (ignored by the game)")
        if c.get("dx") not in p["diagnoses"]:
            errs.append(f"{where}: dx '{c.get('dx')}' is not in diagnoses")
        used.add(c.get("dx"))
        accept, near = c.get("accept", []), c.get("near", {})
        for a in accept:
            if a not in p["diagnoses"]:
                errs.append(f"{where}: accept '{a}' is not in diagnoses")
            if a == c.get("dx"):
                errs.append(f"{where}: accept repeats the dx")
        for n, hint in near.items():
            if n not in p["diagnoses"]:
                errs.append(f"{where}: near '{n}' is not in diagnoses")
            if n == c.get("dx") or n in accept:
                errs.append(f"{where}: near '{n}' is also a correct answer")
            if not str(hint).strip():
                errs.append(f"{where}: near '{n}' needs a hint")
        used.update(accept)
        for k in c.get("c", {}):
            if k not in act_ids:
                errs.append(f"{where}: clue for unknown action '{k}'")
        for k in c.get("key", []):
            if k not in c.get("c", {}):
                errs.append(f"{where}: key evidence '{k}' has no case-specific clue")
        if not c.get("key"):
            warns.append(f"{where}: no 'key' evidence listed (falls back to every overridden clue)")
        if len(c.get("c", {})) < 2:
            warns.append(f"{where}: only {len(c.get('c', {}))} specific clue(s); may be too easy or too hard")
        if c.get("subj") in subjects:
            warns.append(f"{where}: duplicate subject line")
        subjects.add(c.get("subj"))

    # A word from the ticket must never narrow the search to one or two answers including the right one.
    for n, subj, w, m in giveaways(p):
        errs.append(f"case {n} ({subj!r}): searching '{w}' leaves only {', '.join(m)}. Add look-alike diagnoses or drop that synonym")
    cats = {}
    for d in p["diagnoses"].values():
        cats[d["cat"]] = cats.get(d["cat"], 0) + 1
    for cat, n in cats.items():
        if n < 3:
            warns.append(f"category '{cat}' has only {n} diagnoses; the yellow 'right category' hint gives too much away")
    if len(p["cases"]) < 7:
        warns.append("fewer than 7 cases: the daily ticket will repeat within a week")
    return p, errs, warns


def main():
    write = "--write" in sys.argv
    index_path = PACKS / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else []
    order = [e["id"] for e in index]
    packs, failed = {}, False

    for path in sorted(PACKS.glob("*.json")):
        if path.name == "index.json":
            continue
        p, errs, warns = check_pack(path)
        status = "FAIL" if errs else "ok"
        n = len(p["cases"]) if p and "cases" in p else 0
        print(f"[{status}] {path.name}: {n} cases")
        for e in errs:
            print(f"    ERROR  {e}")
        for w in warns:
            print(f"    warn   {w}")
        failed |= bool(errs)
        if p and not errs:
            packs[p["id"]] = {"id": p["id"], "title": p["title"], "blurb": p["blurb"], "file": path.name, "cases": n}

    new_index = [packs[i] for i in order if i in packs] + [packs[i] for i in sorted(packs) if i not in order]
    if write:
        index_path.write_text(json.dumps(new_index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {index_path.relative_to(PACKS.parent.parent)} ({len(new_index)} packs)")
    elif new_index != index:
        print("ERROR  packs/index.json is out of date: run with --write")
        failed = True
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
