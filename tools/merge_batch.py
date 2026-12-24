#!/usr/bin/env python3
"""Merge checked batches into their pack: append-only, so past daily tickets never change.

  python3 tools/merge_batch.py content/batches/linux/*.json

Each batch's cases are shuffled (seeded by the file name) so the daily schedule mixes topics and
avoids the same root cause within a week or the same category on consecutive days, then given permanent ids and appended.
Nothing is written unless the whole resulting pack passes validation. Merged batch files are moved
to content/batches/merged/.
"""
import json, random, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import PACKS, REPEAT_DAYS, check_pack  # noqa: E402
from check_batch import apply_batch  # noqa: E402

ROOT = PACKS.parent.parent


def spread(cases, diagnoses, before, seed):
    """Seeded shuffle that avoids the same root cause within REPEAT_DAYS, and the same
    category back to back, where possible. "before" is the pack's existing cases."""
    rnd = random.Random(seed)
    pool = cases[:]
    rnd.shuffle(pool)
    out = []
    cat = lambda c: diagnoses.get(c["dx"], {}).get("cat")
    while pool:
        recent = (before[-REPEAT_DAYS:] + out)[-REPEAT_DAYS:]
        used, last = {c["dx"] for c in recent}, recent[-1] if recent else None
        fresh = [c for c in pool if c["dx"] not in used]
        pick = next((c for c in fresh if not last or cat(c) != cat(last)), None) or (fresh or pool)[0]
        pool.remove(pick)
        out.append(pick)
    return out


def main():
    files = [Path(a) for a in sys.argv[1:]]
    if not files:
        sys.exit(__doc__)
    by_pack = {}
    for f in files:
        b = json.loads(f.read_text(encoding="utf-8"))
        by_pack.setdefault(b["pack"], []).append((f, b))
    failed = False
    for pack_id, batches in by_pack.items():
        path = PACKS / f"{pack_id}.json"
        pack = json.loads(path.read_text(encoding="utf-8"))
        before = len(pack["cases"])
        pack_failed = False
        for f, b in sorted(batches, key=lambda x: x[0].name):
            nums = [int(c["id"].split("-")[1]) for c in pack["cases"]] or [0]
            diag = {**pack["diagnoses"], **(b.get("new_diagnoses") or {})}
            b = {**b, "cases": spread(b["cases"], diag, pack["cases"], f.name)}
            pack, _, errs = apply_batch(pack, b, max(nums) + 1)
            if errs:
                print(f"FAIL {f}: " + "; ".join(errs))
                pack_failed = True
        errs, _ = check_pack(pack, pack_id)
        if errs or pack_failed:
            print(f"FAIL {pack_id}: not written. {len(errs)} problem(s):")
            for e in errs[:30]:
                print("  -", e)
            failed = True
            continue
        path.write_text(json.dumps(pack, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        done = ROOT / "content" / "batches" / "merged" / pack_id
        done.mkdir(parents=True, exist_ok=True)
        for f, _ in batches:
            shutil.move(str(f), done / f.name)
        print(f"OK   {pack_id}: {before} → {len(pack['cases'])} cases")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
