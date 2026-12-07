# Content queue: ONE helper at a time, BREADTH FIRST (user request, 2026-12-06)

Goal: get every pack shippable with ~2 weeks of tickets fast, then deepen over later sessions.
Run the next helper only after the previous one reports back. Merge its batches, add review notes to
content/REVIEW.md, register new packs (tools/validate.py --write), commit, then resume the next.
If the usage limit hits, stop and wait for the user.

**Commit after EVERY step** (user tests during reset windows). Before each commit:
`tools/precommit.sh` must print PASS (validator + browser test). Only packs that pass go
into index.json; unfinished drafts (site/packs/<new>.json not yet registered, unmerged batches) stay
uncommitted, so every commit is playable with `npm run dev`.

## 2026-12-07 restructure (user request)
Nine packs became five: Helpdesk + A+ → Helpdesk (577), Cloud + Kubernetes → Cloud (150),
Virtualization split (Hyper-V → Windows Server, vSphere/storage → Linux), SOC removed (still in git history).
App renamed Root Cause; every ticket is a day.

## 2026-12-07 (later): no future days
Each pack got a start_date so that 30 tickets are queued ahead and the rest are past days. Keep every
pack's queue above ~2 weeks (validate.py shows "N days queued ahead"); add tickets as it shrinks.

## Remaining to a full year (365 days each), one helper at a time, ~30-40 tickets per turn
- [done] Helpdesk 577, Linux 413
- Windows Server, AD & Hyper-V: 102 → 365 (Windows Server writer; Hyper-V via the virt set)
- Packet Captures: 75 → 365 (Networkle founder)
- Cloud & Kubernetes: 150 → 365 (Cloud and Kubernetes founders; k8s tickets need "set": "k8s")

## History
## Round 1: every pack shippable (~15 tickets each)
1. [done] Networkle (45)
2. [done] Windows Server (15)
3. [done] SOC (15)
4. [done] Virtualization (15)
5. [done] Kubernetes (15)
6. [done] Cloud (15)

## Round 2: deepen, thinnest packs first (one helper at a time, ~30-40 tickets per turn)
- [done] Linux: all four writers complete → 365 (a full year)
- [done] Windows Server, SOC, Virtualization, Kubernetes, Cloud → 45 each
- Round 3 (now): the six 45-ticket packs +30 each → ~75: Networkle, Windows Server, SOC, Virtualization, Kubernetes, Cloud
- Then: core packs (Linux D/A/C, Helpdesk A/B, A+ B/C) and new packs alternating, until each reaches 365
