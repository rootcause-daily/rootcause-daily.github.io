# Root Cause ticket-writing brief (read fully before writing)

Root Cause is a daily IT troubleshooting puzzle and teaching aid. A player reads a ticket, spends
"clues" on troubleshooting actions (each returns a finding), and guesses the root cause from the
pack's list of diagnoses. Afterwards they see the key evidence and a one-line lesson.
Players are helpdesk techs, sysadmins and students. Accuracy matters: this is used for teaching.

Project root: `/home/administrator/ticketdle`. Packs live in `site/packs/<pack>.json`.

## Your output
Write **batch files** at the path your task gives you, each holding about **20 cases**:
`content/batches/<pack>/<your-tag>-1.json`, `-2.json`, ... Never edit `site/packs/*.json`
(unless your task explicitly says you are founding a new pack), never touch app code, never run git.

```json
{
  "pack": "linux",
  "new_diagnoses": {
    "example_new_cause": {"name": "Short root-cause name", "cat": "<existing category id>", "aka": ["search", "synonyms"]}
  },
  "cases": [
    {
      "dx": "fw_block",
      "from": "Sam, Web team",
      "subj": "Metrics endpoint on mon02 never answers",
      "body": "curl from my laptop to http://mon02:9100/metrics just hangs. On the box itself it works.",
      "c": {
        "ss":  "tcp LISTEN *:9100 users:((\"node_exporter\",pid=733))",
        "fw":  "nft list ruleset: chain input { policy drop; tcp dport 22 accept; ct state established accept }",
        "ip":  {"pcap": [["0.000000", "10.0.9.14", "10.0.4.31", "TCP", 74, "52144 → 9100 [SYN] Seq=0 Win=64240 Len=0 MSS=1460"],
                         ["1.012411", "10.0.9.14", "10.0.4.31", "TCP", 74, "[TCP Retransmission] 52144 → 9100 [SYN] Seq=0 Win=64240 Len=0"]],
                "note": "tcpdump on mon02: SYNs arrive, nothing goes back."}
      },
      "key": ["fw", "ip"],
      "why": "Two or three sentences: what actually happened and how the evidence shows it.",
      "lesson": "The transferable rule a student should remember next time.",
      "topics": ["Networking", "Firewalls"],
      "accept": ["other_dx_that_is_the_same_fault"],
      "near": {"some_dx": "Hint shown when the player names a symptom instead of the cause."}
    }
  ]
}
```

- `dx`, `accept` and `near` keys must be diagnosis ids from the pack (or your `new_diagnoses`).
- `c` maps **action ids** from the pack to case-specific findings. Actions you don't override
  return the pack's `default` ("looks normal"), so overrides must not contradict defaults you rely on.
- A finding is either a **string** (multi-line terminal output is fine, use `\n`), or an object:
  - `{"pcap": [[time, src, dst, proto, length, info], ...], "note": "..."}`: Wireshark-style packet
    list. Prefix a row with a frame number (7 items) when showing a filtered subset.
  - `{"table": {"columns": [...], "rows": [[...], ...]}, "note": "..."}`: log/query results.
- `accept`: other diagnoses that are genuinely **the same fault** described differently (rare).
- `near`: plausible wrong answers that name a **symptom** (optional, 0-2 per case, with a nudging hint).
- Omit `id`: ids are assigned at merge.

## Rules the checker enforces (`python3 tools/check_batch.py <file>` must print OK)
- Required: dx, from, subj, body, c (**at least 3** clues), key (decisive evidence, each in `c`), why, lesson.
- **No giveaways:** no word in the subject/body may narrow the search box to ≤2 answers that include the
  right one. If it fails, add realistic look-alike diagnoses via `new_diagnoses` (same area, plausible)
  or reword the ticket. Never stuff fake synonyms.
- **No near-duplicates:** wording must not closely match any existing ticket (Jaccard ≥ 0.55 fails).
- **Spread:** a root cause can be the answer at most max(6, 4% of the pack) times in total.
- Subjects must be unique.

## Quality bar (the checker can't see these, so you must)
1. **Technically correct.** Real commands, real output formats, real event IDs and error strings. If
   unsure about a detail, leave it out or pick something you're certain of. Wrong teaching is worse than none.
2. **Solvable and fair.** The key evidence should point clearly to one answer. Include at least one
   **red herring** or rule-out clue (something suspicious that turns out fine). Make other look-alike
   diagnoses clearly wrong given the evidence.
3. **The ticket describes symptoms in the requester's voice**, not the cause. Vary voices: end users,
   managers, devs, monitoring alerts, other admins. Vague, frustrated, sometimes wrong about the cause.
4. **Variety.** The same root cause must appear in clearly different situations (different systems,
   triggers, evidence, people). Vary subject styles. No two tickets should feel like reskins.
5. **Fictional and safe data only.** Invented names/companies; hostnames like `web03`, `files01`,
   `*.corp.example`, `example.com`; IPs from RFC 1918 (10/8, 172.16/12, 192.168/16) or documentation
   ranges (192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24, 2001:db8::/32). No real people, no real
   customer names, no real public IPs, no secrets/keys that look real, no real malware hashes.
   Vendor/product names (Windows, VMware, AWS, Kubernetes...) are fine as topics.
6. **Lessons are transferable rules** ("169.254.x.x = no DHCP answer"), not a repeat of `why`.
7. Keep findings concise: a few lines of output, or a packet/log table of roughly 3-15 rows.
8. English, plain style. Use `topics` for 1-3 short tags (e.g. exam domain names or technologies).

## Scratch files
Keep any helper scripts in your OWN folder: `<scratchpad>/<your-tag>/` (e.g. `.../scratchpad/linux-d/`).
The scratchpad is shared with other helpers; never run or overwrite a script you didn't write.

## Workflow
1. Read the pack file (`site/packs/<pack>.json`): categories, actions (ids, labels, defaults),
   diagnoses (names, aka), and skim existing cases for style and to avoid overlap.
2. Write ~20 cases into a batch file, run the checker, fix every problem, repeat until OK.
   Then the next file. Keep going until you reach your target count.
3. Stay inside your assigned root causes (your task lists them). You may add a few `new_diagnoses`
   (look-alikes or genuinely missing causes) but check the pack first so you don't duplicate one.
4. Finish with a short report: files written, number of cases, new diagnoses added, anything
   you were unsure about technically (so a human can review it).
