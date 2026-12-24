# Writing tickets and packs

A pack is one JSON file in `site/packs/`. Its file name must match its `id`. After adding or
renaming a pack, run `python3 tools/validate.py --write` to update `packs/index.json`.

## Pack structure

```jsonc
{
  "id": "linux",                         // lowercase, = file name
  "title": "Linux Admin",                // shown on the pack button
  "blurb": "One-line description",       // tooltip
  "disclaimer": "optional footer text",  // e.g. trademark / not-affiliated notice
  "categories": { "net": "Networking", "fs": "Storage" },          // drive the 🟨 'right category' hint
  "actions": [                                                      // the troubleshooting buttons
    { "id": "df", "label": "df -h && df -i", "group": "Resources",
      "default": "All filesystems below 60% space and 10% inodes." } // shown when a case has no specific clue
  ],
  "diagnoses": {                                                    // the answer list (include distractors!)
    "inode": { "name": "Inode exhaustion", "cat": "fs",
               "aka": ["inodes", "too many files", "no space left"] }   // synonyms people will type in search
  },
  "cases": [ /* tickets, see below */ ]
}
```

## Schedule (start_date)
Each pack has `"start_date": "YYYY-MM-DD"`: the date of its day #1. Day N is the pack's Nth ticket.
Today and every earlier day are playable; later tickets stay hidden until their day. New batches are
appended to the end, so they extend the queue of upcoming days. `tools/validate.py` prints how many
days each pack has queued ahead and warns when it drops below 14: that's when to add tickets.
Never change start_date on a live pack, and avoid reordering cases: it changes which ticket a past day (and any
shared day link) shows. Saved games do follow their ticket to its new day (`migrateMoved` in app.js).
The same root cause shouldn't be the answer twice within 7 days: `tools/merge_batch.py` spreads new batches
that way and `tools/validate.py` warns about repeats.

## Button sets (packs that cover more than one area)
A pack can have several sets of troubleshooting buttons instead of one `actions` list:
`"action_sets": {"linux": [...], "virt": [...]}` plus `"default_set": "linux"`. A ticket uses the
default set unless it says `"set": "virt"`; its clues must use that set's action ids. Merged packs today:
Helpdesk (`helpdesk`, `aplus`), Linux (`linux`, `virt`), Windows Server (`winserver`, `virt`),
Cloud (`cloud`, `k8s`).

## A ticket

```jsonc
{
  "dx": "inode",                                  // the answer (a key in diagnoses)
  "from": "Dev team",                             // fictional requester
  "subj": "'No space left on device' but disk is half empty",
  "body": "What the user actually wrote: vague, emotional, realistic.",
  "c": {                                          // case-specific clue per action id
    "df":  "df -h: / 41% used. df -i: / IUse% 100%",
    "journal": "postdrop: No space left on device"
  },
  "key": ["df"],                                  // the decisive evidence (highlighted afterwards)
  "why": "What happened, in two or three sentences.",
  "lesson": "The general rule to remember next time.",      // optional, but this is the teaching part
  "topics": ["Filesystems"],                                 // optional tags, shown as chips
  "p1": true,                                                // optional: force the P1 badge
  "accept": ["failed_disk"],                                 // optional: other answers that are ALSO correct
  "near": { "disk_full": "It is full, but why didn't deleting the log help?" }  // optional: symptom-not-cause hints
}
```

## How wrong guesses reveal findings
Each wrong guess reveals one case-specific clue (an entry in `c`) the player hasn't seen yet, for free:
first the clues that are **not** in `key` (in the pack's action order), then the `key` clues.
So early misses give context and later misses give the decisive evidence. Give each ticket
3–5 clues in `c`, so a struggling player gets a few unlocks before the guesses run out.

## Overlapping root causes
Real faults chain together (a failed disk *causes* a degraded RAID). Handle that per ticket:
- **`accept`**: other diagnoses that describe the *same fault* and should count as solved (green).
  The result screen says the player's answer is also correct.
- **`near`**: diagnoses that name a *symptom* rather than the cause. They show in orange with your
  hint, unlock a finding like any wrong guess, and count as a wrong guess for the score.
- Give every diagnosis a few **`aka`** synonyms. Search matches name, synonyms, category and word
  forms ("fail" finds failed / failing / failure).

## What makes a good ticket
- **The ticket body alone shouldn't give it away.** The user describes symptoms, not causes.
- **Make it solvable.** At least one clue in `key` should point clearly at the answer.
- **Add a red herring.** One clue that looks suspicious but rules something out teaches
  elimination (e.g. "firewall allows 5432" when the service is bound to localhost).
- **Use defaults on purpose.** Any action you don't override gives a "normal" answer. That
  rules things out, so make sure the default doesn't contradict your story.
- **Same-category distractors** make the 🟨 hint useful. Each category should have 3+ diagnoses.
- **No giveaway searches.** If a word from the ticket (like "ssh") leaves only one or two root causes,
  and one of them is the answer, the search gives it away. Add realistic look-alikes (for SSH: key not in
  authorized_keys, sshd config, wrong client key…), and keep ticket symptoms out of `aka`.
  `tools/validate.py` fails on this; `python3 tools/giveaways.py` shows each case.
- **Keep it fictional.** No real people, companies, public IPs or internal hostnames.
  Use RFC 5737 / RFC 1918 addresses and `example.com`.
- **Teaching packs**: write the `lesson` as the transferable rule ("169.254.x.x = no DHCP
  answer"), not a repeat of `why`. Put exam objective names in `topics` if you want to map to a syllabus.

Run `python3 tools/validate.py` after editing. It catches unknown action ids, missing answers,
key evidence without a clue, duplicate names and too-easy cases.
