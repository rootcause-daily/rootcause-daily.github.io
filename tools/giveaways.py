#!/usr/bin/env python3
"""Find "giveaway" searches: a word from the ticket that, typed into the search box,
leaves only one or two root causes, one of which is the answer.

Mirrors the search in site/js/app.js (stems, synonyms, category, id).
  python3 tools/giveaways.py            # report all packs
  python3 tools/giveaways.py linux      # one pack
Used by tools/validate.py as a warning.
"""
import json, re, sys
from pathlib import Path

PACKS = Path(__file__).resolve().parent.parent / "site" / "packs"
SUFFIXES = ["ations", "ation", "ings", "ing", "ures", "ure", "ions", "ion", "ers", "er", "ed", "es", "ly", "s"]
STOP = set("""the and for but not you your our are was were has have had its it's this that with from into just all any
can can't cannot won't don't doesn't didn't isn't too very now then than when what who why how out off over only same
some more most other they them their there here been being also again still even ever never every everyone nobody none
says said say get got gets set new old one two three four five six ten day days week hour hours minute minutes today
yesterday morning night since after before while about like thing things work works working fine help please team
user users people someone everything anything nothing keep keeps kept make made seem seems tried trying try use used
using went goes going come came back down why""".split())


def stem(w):
    for s in SUFFIXES:
        if len(w) - len(s) >= 3 and w.endswith(s):
            return w[: -len(s)]
    return w


def tokens(s):
    return [stem(t) for t in re.split(r"[^a-z0-9.+^%-]+", s.lower()) if t]


def tok_match(q, t):
    return t.startswith(q) or (len(q) >= 4 and len(t) >= 4 and q.startswith(t))


def index(pack):
    out = {}
    for k, d in pack["diagnoses"].items():
        out[k] = [tokens(d["name"]), tokens(" ".join(d.get("aka", []))),
                  tokens(pack["categories"][d["cat"]]), tokens(k.replace("_", " "))]
    return out


def search(idx, word):
    q = tokens(word)
    if not q:
        return []
    return [k for k, fields in idx.items() if all(any(tok_match(t, x) for f in fields for x in f) for t in q)]


def giveaways(pack):
    """Yield (case_no, subject, word, matches) for words that narrow the answer to <= 2 options."""
    idx = index(pack)
    for n, c in enumerate(pack["cases"], 1):
        correct = {c["dx"], *c.get("accept", [])}
        words = {w.strip(".,:;!?()'\"").lower() for w in re.split(r"\s+", c["subj"] + " " + c["body"])}
        for w in sorted(words):
            if len(w) < 3 or w in STOP or not re.search(r"[a-z]", w):
                continue
            m = search(idx, w)
            if 0 < len(m) <= 2 and correct & set(m):
                yield n, c["subj"], w, m


def main():
    only = sys.argv[1:]
    total = 0
    for path in sorted(PACKS.glob("*.json")):
        if path.name == "index.json" or (only and path.stem not in only):
            continue
        pack = json.loads(path.read_text())
        hits = list(giveaways(pack))
        total += len(hits)
        print(f"{path.stem}: {len(hits)} giveaway search(es)")
        for n, subj, w, m in hits:
            print(f"  case {n:>2} {subj[:44]!r:48} '{w}' → {', '.join(m)}")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
