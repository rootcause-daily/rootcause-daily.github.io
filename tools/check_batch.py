#!/usr/bin/env python3
"""Check a batch of new tickets against its pack, before it is merged.

  python3 tools/check_batch.py content/batches/linux/batch-a.json

Batch file format:
  {
    "pack": "linux",
    "new_diagnoses": { "some_id": {"name": "...", "cat": "<category id>", "aka": ["..."]} },   # optional
    "cases": [ { "dx": ..., "from": ..., "subj": ..., "body": ..., "c": {...}, "key": [...],
                 "why": ..., "lesson": ..., "topics": [...], "accept": [...], "near": {...} }, ... ]
  }
Cases get their permanent "id" when merged (tools/merge_batch.py), so leave it out.
Exit code 0 = ready to merge.
"""
import copy, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import PACKS, check_pack  # noqa: E402


def apply_batch(pack, batch, first_no):
    """Return (combined pack, indexes of batch cases, errors) without touching disk."""
    p = copy.deepcopy(pack)
    errs = []
    names = {d["name"].lower(): k for k, d in p["diagnoses"].items()}
    for k, d in (batch.get("new_diagnoses") or {}).items():
        if k in p["diagnoses"]:
            if p["diagnoses"][k]["name"] != d.get("name"):
                errs.append(f"new diagnosis id '{k}' already exists as {p['diagnoses'][k]['name']!r}")
            continue
        if str(d.get("name", "")).lower() in names:
            errs.append(f"new diagnosis {d.get('name')!r} duplicates existing id '{names[d['name'].lower()]}'")
            continue
        p["diagnoses"][k] = d
        names[str(d.get("name", "")).lower()] = k
    start = len(p["cases"])
    al = p.get("aliases", {})
    for n, c in enumerate(batch.get("cases", [])):
        c = dict(c)
        if al:                                            # retired (merged) diagnosis ids → current ones
            c["dx"] = al.get(c.get("dx"), c.get("dx"))
            if "accept" in c:
                c["accept"] = [x for x in dict.fromkeys(al.get(a, a) for a in c["accept"]) if x != c["dx"]]
                if not c["accept"]:
                    del c["accept"]
            if "near" in c:
                c["near"] = {al.get(k, k): v for k, v in c["near"].items()
                             if al.get(k, k) != c["dx"] and al.get(k, k) not in c.get("accept", [])}
                if not c["near"]:
                    del c["near"]
        c.pop("id", None)
        c = {"id": f"{p['id_prefix']}-{first_no + n:04d}", **c}
        p["cases"].append(c)
    return p, set(range(start, len(p["cases"]))), errs


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = Path(sys.argv[1])
    try:
        batch = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        sys.exit(f"FAIL {path}: invalid JSON: {e}")
    pack_path = PACKS / f"{batch.get('pack')}.json"
    if not pack_path.exists():
        sys.exit(f"FAIL {path}: unknown pack {batch.get('pack')!r}")
    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    if not batch.get("cases"):
        sys.exit(f"FAIL {path}: no cases")
    combined, mine, errs = apply_batch(pack, batch, 9000)
    e2, _ = check_pack(combined, pack["id"], only=mine)
    errs += e2
    n = len(batch["cases"])
    dist = {}
    for c in batch["cases"]:
        dist[c.get("dx")] = dist.get(c.get("dx"), 0) + 1
    if errs:
        print(f"FAIL {path}: {n} cases, {len(errs)} problem(s):")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    print(f"OK   {path}: {n} cases ready to merge ({len(dist)} different root causes, "
          f"{len(batch.get('new_diagnoses') or {})} new diagnoses)")


if __name__ == "__main__":
    main()
