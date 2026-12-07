# Content queue: ONE helper at a time, BREADTH FIRST (user request, 2026-12-06)

Goal: get every pack shippable with ~2 weeks of tickets fast, then deepen over later sessions.
Run the next helper only after the previous one reports back. Merge its batches, add review notes to
content/REVIEW.md, register new packs (tools/validate.py --write), commit, then resume the next.
If the usage limit hits, stop and wait for the user.

**Commit after EVERY step** (user tests during reset windows). Before each commit:
`python3 tools/validate.py` (no errors) and `python3 tests/smoke.py` (PASS). Only packs that pass go
into index.json; unfinished drafts (site/packs/<new>.json not yet registered, unmerged batches) stay
uncommitted, so every commit is playable with `npm run dev`.

## Round 1: every pack shippable (~15 tickets each)
1. [running] Networkle founder: finishing 45 starter tickets (left running at user's request)
2. Windows Server founder: fix founder-1 (15 drafted, giveaway words) → stop
3. SOC founder: fix founder-1 (15 drafted) → stop
4. Virtualization founder: fix founder-1 (15 drafted) → stop
5. Kubernetes founder: finish skeleton + ~15 tickets → stop
6. Cloud founder: skeleton + ~15 tickets → stop

## Round 2: deepen (one helper at a time, ~1-2 batches each, rotate packs)
- Linux D, A, C (unblocks Linux B's 87 pending tickets)
- Helpdesk B, A; A+ C, B
- New packs: rotate writers, ~40 tickets per turn, until each reaches 365
