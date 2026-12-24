#!/usr/bin/env python3
"""Validate Root Cause content packs and (re)build site/packs/index.json.

Usage:
  python3 tools/validate.py            # check packs + index, exit 1 on errors
  python3 tools/validate.py --write    # also regenerate index.json (keeps existing order, appends new packs)

check_pack() is also used by tools/check_batch.py and tools/merge_batch.py.
Standard library only, so it runs anywhere (local, CI, Cloud Shell).
"""
import datetime, json, math, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from giveaways import giveaways, STOP  # noqa: E402

PACKS = Path(__file__).resolve().parent.parent / "site" / "packs"
ID_RE = re.compile(r"^[a-z0-9_]+$")
CASE_ID_RE = re.compile(r"^[a-z0-9]+-\d{4}$")
CASE_FIELDS = {"id", "set", "dx", "from", "subj", "body", "c", "why", "key", "lesson", "topics", "p1", "accept", "near"}
REQUIRED_CASE = ("id", "dx", "from", "subj", "body", "c", "why")
REPEAT_DAYS = 7   # the same root cause should not be the answer twice within this many days
TOP_FIELDS = ("id", "id_prefix", "title", "blurb", "start_date", "categories", "diagnoses", "cases")
SIMILAR = 0.55          # Jaccard similarity of ticket wording that counts as a near-duplicate


def words(text):
    return {w for w in re.findall(r"[a-z0-9][a-z0-9.+-]{2,}", text.lower()) if w not in STOP}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def check_clue(v, where, k):
    """A finding is a string, or {pcap: rows} / {table: {columns, rows}} with an optional note."""
    if isinstance(v, str):
        return [] if v.strip() else [f"{where}: clue '{k}' is empty"]
    if not isinstance(v, dict) or not ({"pcap", "table"} & set(v)) or set(v) - {"pcap", "table", "note"}:
        return [f"{where}: clue '{k}' must be text, or an object with 'pcap' and/or 'table' (+ optional 'note')"]
    errs = []
    if "pcap" in v:
        rows = v["pcap"]
        if not isinstance(rows, list) or not rows:
            errs.append(f"{where}: clue '{k}' pcap must be a non-empty list of rows")
        else:
            for r in rows:
                if not isinstance(r, list) or len(r) not in (6, 7):
                    errs.append(f"{where}: clue '{k}' pcap row must be [time, src, dst, proto, len, info] (optionally prefixed by frame no.): {r!r}")
                    break
    if "table" in v:
        t = v["table"]
        cols = t.get("columns") if isinstance(t, dict) else None
        rows = t.get("rows") if isinstance(t, dict) else None
        if not isinstance(cols, list) or not cols or not isinstance(rows, list) or not rows:
            errs.append(f"{where}: clue '{k}' table needs 'columns' and non-empty 'rows'")
        elif any(not isinstance(r, list) or len(r) != len(cols) for r in rows):
            errs.append(f"{where}: clue '{k}' table rows must each have {len(cols)} cells")
    if "note" in v and not isinstance(v["note"], str):
        errs.append(f"{where}: clue '{k}' note must be text")
    return errs


def repeats(cases):
    """[(day, days since the last time, dx)] for answers that come back within REPEAT_DAYS."""
    last, out = {}, []
    for i, c in enumerate(cases):
        dx = c.get("dx")
        if dx in last and i - last[dx] <= REPEAT_DAYS:
            out.append((i + 1, i - last[dx], dx))
        last[dx] = i
    return out


def check_pack(p, name=None, only=None):
    """Return (errors, warnings). `only`: set of case indexes (0-based) whose problems to report
    (batch checking); pack-wide checks are still applied to those cases against the whole pack."""
    errs, warns = [], []
    for f in TOP_FIELDS:
        if f not in p:
            errs.append(f"missing top-level field '{f}'")
    if ("actions" in p) == ("action_sets" in p):
        errs.append("give either 'actions' (one button set) or 'action_sets' + 'default_set'")
    if errs:
        return errs, warns
    if name and p["id"] != name:
        errs.append(f"id '{p['id']}' must match file name '{name}'")
    mine = (lambda i: True) if only is None else (lambda i: i in only)

    cats = p["categories"]
    # Button sets: a pack has one ('actions') or several ('action_sets'); each case uses its 'set'
    # (default: 'default_set'). Every set is checked like a standalone action list.
    sets = p.get("action_sets") or {"": p.get("actions", [])}
    default_set = p.get("default_set", "")
    if "action_sets" in p and default_set not in sets:
        errs.append(f"default_set '{default_set}' is not one of action_sets")
    set_ids = {}
    for sname, acts in sets.items():
        ids = [a.get("id") for a in acts]
        for i, a in enumerate(acts):
            for f in ("id", "label", "group", "default"):
                if not a.get(f):
                    errs.append(f"action set '{sname}' #{i} missing '{f}'")
        if len(set(ids)) != len(ids):
            errs.append(f"duplicate action ids in set '{sname}'")
        set_ids[sname] = set(ids)
    required = p.get("required_clues", [])
    for r in required:
        if not any(r in ids for ids in set_ids.values()):
            errs.append(f"required_clues names unknown action '{r}'")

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
        elif not aka and only is None:
            warns.append(f"diagnosis '{k}' has no 'aka' synonyms (harder to find in search)")
    # aliases: retired diagnosis ids (merged duplicates) → the id that replaced them. Saved games and
    # older batches may still use the old ids; the app and check_batch map them.
    for a, t in p.get("aliases", {}).items():
        if a in p["diagnoses"]:
            errs.append(f"alias '{a}' is also a live diagnosis id")
        if t not in p["diagnoses"]:
            errs.append(f"alias '{a}' points at unknown diagnosis '{t}'")
    # Same root cause under two names (e.g. "Failed graphics card" / "Failing graphics card") would mark a
    # right answer wrong. Catch names that are identical after word-form stemming; paraphrases need review.
    from giveaways import tokens as _tok
    _filler = {"the", "a", "an", "of", "or", "on", "in", "to", "and", "for", "by", "with", "bad", "faulty", "fail", "wrong"}
    seen_names = {}
    for k, d in p["diagnoses"].items():
        sig = frozenset(t for t in _tok(d.get("name", "")) if t not in _filler)
        if sig and sig in seen_names:
            errs.append(f"diagnoses '{seen_names[sig]}' and '{k}' look like the same root cause ({d.get('name')!r}); merge them via 'aliases'")
        seen_names.setdefault(sig, k)
    names = [d.get("name", "").lower() for d in p["diagnoses"].values()]
    dupes = {n for n in names if names.count(n) > 1}
    if dupes:
        errs.append(f"duplicate diagnosis names: {', '.join(sorted(dupes))}")

    ids, subjects, texts, dx_count = {}, {}, [], {}
    for i, c in enumerate(p["cases"]):
        where = f"case {i + 1} [{c.get('id', '?')}] ({c.get('subj', '?')!r})"
        e = []
        for f in REQUIRED_CASE:
            if f not in c or c[f] in ("", None):
                e.append(f"{where}: missing '{f}'")
        for f in c:
            if f not in CASE_FIELDS:
                e.append(f"{where}: unknown field '{f}'")
        cid = c.get("id", "")
        if cid and not CASE_ID_RE.match(cid):
            e.append(f"{where}: id must look like '{p['id_prefix']}-0001'")
        if cid in ids:
            e.append(f"{where}: duplicate id (also case {ids[cid] + 1})")
        ids.setdefault(cid, i)
        if c.get("dx") not in p["diagnoses"]:
            e.append(f"{where}: dx '{c.get('dx')}' is not in diagnoses")
        dx_count[c.get("dx")] = dx_count.get(c.get("dx"), 0) + 1
        accept, near = c.get("accept", []), c.get("near", {})
        for a in accept:
            if a not in p["diagnoses"]:
                e.append(f"{where}: accept '{a}' is not in diagnoses")
            if a == c.get("dx"):
                e.append(f"{where}: accept repeats the dx")
        for n_, hint in near.items():
            if n_ not in p["diagnoses"]:
                e.append(f"{where}: near '{n_}' is not in diagnoses")
            if n_ == c.get("dx") or n_ in accept:
                e.append(f"{where}: near '{n_}' is also a correct answer")
            if not str(hint).strip():
                e.append(f"{where}: near '{n_}' needs a hint")
        clues = c.get("c", {})
        cset = c.get("set", default_set)
        if cset not in set_ids:
            e.append(f"{where}: unknown action set '{cset}'")
        act_ids = set_ids.get(cset, set())
        for k, v in clues.items():
            if k not in act_ids:
                e.append(f"{where}: clue for unknown action '{k}'")
            e += check_clue(v, where, k)
        for r in required:
            if r not in clues:
                e.append(f"{where}: this pack requires a '{r}' clue")
        keys = c.get("key", [])
        if not keys:
            e.append(f"{where}: list the decisive evidence in 'key'")
        for k in keys:
            if k not in clues:
                e.append(f"{where}: key evidence '{k}' has no case-specific clue")
        if len(clues) < 3:
            e.append(f"{where}: needs at least 3 case-specific clues (has {len(clues)})")
        if not c.get("lesson"):
            e.append(f"{where}: missing 'lesson' (the teaching takeaway)")
        subj = str(c.get("subj", "")).strip().lower()
        if subj in subjects:
            e.append(f"{where}: same subject as case {subjects[subj] + 1}")
        subjects.setdefault(subj, i)
        w = words(f"{c.get('subj', '')} {c.get('body', '')}")
        for j, wj in texts:
            if (mine(i) or mine(j)) and jaccard(w, wj) >= SIMILAR:
                e.append(f"{where}: wording too similar to case {j + 1} ({p['cases'][j].get('subj')!r})")
                break
        texts.append((i, w))
        if mine(i):
            errs += e

    # Spread answers out: with N cases, no root cause may be the answer more than max(6, 4% of N) times.
    cap = max(6, math.ceil(0.04 * len(p["cases"])))
    for dx, n in dx_count.items():
        if n > cap and (only is None or any(p["cases"][i].get("dx") == dx for i in only)):
            errs.append(f"root cause '{dx}' is the answer {n} times (max {cap}); use other root causes")

    # A word from the ticket must never narrow the search to one or two answers including the right one.
    for n, subj, w, m in giveaways(p):
        if mine(n - 1):
            errs.append(f"case {n} ({subj!r}): searching '{w}' leaves only {', '.join(m)}. Add look-alike diagnoses or drop that synonym")
    try:
        start = datetime.date.fromisoformat(p["start_date"])
    except ValueError:
        errs.append("start_date must be YYYY-MM-DD (the date of day #1)")
        start = None
    if only is None and start:
        today_no = (datetime.date.today() - start).days + 1
        ahead = len(p["cases"]) - today_no
        if ahead < 14:
            warns.append(f"only {ahead} days of tickets queued ahead (today is day #{today_no}); add more tickets soon")
    if only is None:
        reps = repeats(p["cases"])
        if reps:
            warns.append(f"{len(reps)} root cause(s) repeat within {REPEAT_DAYS} days: "
                         + ", ".join(f"day {n} ({dx}, {gap} days after the last)" for n, gap, dx in reps[:5]))
        cat_n = {}
        for d in p["diagnoses"].values():
            cat_n[d["cat"]] = cat_n.get(d["cat"], 0) + 1
        for cat, n in cat_n.items():
            if n < 3:
                warns.append(f"category '{cat}' has only {n} diagnoses; the yellow 'right category' hint gives too much away")
    return errs, warns


def main():
    write = "--write" in sys.argv
    index_path = PACKS / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else []
    order = [e["id"] for e in index]
    packs, failed = {}, False

    for path in sorted(PACKS.glob("*.json")):
        if path.name == "index.json":
            continue
        try:
            p = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[FAIL] {path.name}: invalid JSON: {e}")
            failed = True
            continue
        errs, warns = check_pack(p, path.stem)
        n = len(p.get("cases", []))
        sched = ""
        try:
            t = (datetime.date.today() - datetime.date.fromisoformat(p["start_date"])).days + 1
            sched = f", today is day #{t}, {n - t} days queued ahead"
        except Exception:
            pass
        print(f"[{'FAIL' if errs else 'ok'}] {path.name}: {n} cases, {len(p.get('diagnoses', {}))} root causes{sched}")
        for e in errs[:40]:
            print(f"    ERROR  {e}")
        if len(errs) > 40:
            print(f"    ... and {len(errs) - 40} more errors")
        for w in warns:
            print(f"    warn   {w}")
        failed |= bool(errs)
        if not errs and n == 0:
            print("    (no tickets yet: not listed in the game)")
        if not errs and n > 0:
            packs[p["id"]] = {"id": p["id"], "title": p["title"], "blurb": p["blurb"], "file": path.name, "cases": n,
                              "start_date": p["start_date"]}

    # The page carries the CSP as a <meta> tag too (for GitHub Pages, which can't set headers):
    # it must match the header version, minus frame-ancestors (not allowed in <meta>).
    site = PACKS.parent
    csp = json.loads((site / "staticwebapp.config.json").read_text())["globalHeaders"]["Content-Security-Policy"]
    want = "; ".join(d for d in csp.split("; ") if not d.startswith("frame-ancestors"))
    m = re.search(r'http-equiv="Content-Security-Policy" content="([^"]*)"', (site / "index.html").read_text())
    if not m or m.group(1) != want:
        print("ERROR  index.html <meta> CSP differs from site/staticwebapp.config.json (minus frame-ancestors)")
        failed = True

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
