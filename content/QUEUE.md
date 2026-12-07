# Content queue: ONE helper at a time (user request, 2026-12-06)

Run the next helper only after the previous one reports back. Merge its batches, add its review
notes to content/REVIEW.md, commit, then resume the next. If the usage limit hits, stop and wait.

## Wave 1 (resume existing helpers)
1. [running] Networkle founder: skeleton done, founder-1 in progress
2. Linux D, then Linux A, then Linux C (Linux B's 87 tickets are pending; they merge once the pack is big enough)
3. Helpdesk B, then Helpdesk A
4. A+ C (file 1 merged), then A+ B
5. Founders: Windows Server, SOC, Virtualization, Cloud, Kubernetes

## Wave 2 (after founders): fill each new pack to 365, one writer at a time
