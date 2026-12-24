#!/usr/bin/env python3
"""Browser smoke test: every day of every pack renders in headless Firefox (served with the
production CSP), one full game per pack, the days menu, button sets, search, and persistence.

Needs: Firefox + geckodriver on PATH (or GECKODRIVER=/path). Standard library only.
  python3 tests/smoke.py
"""
import datetime, json, os, shutil, socket, subprocess, sys, threading, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from serve import make_server  # noqa: E402


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Browser:
    def __init__(self):
        gh_dir = os.environ.get("GECKOWEBDRIVER")  # set on GitHub-hosted Ubuntu runners
        exe = (os.environ.get("GECKODRIVER") or shutil.which("geckodriver")
               or (gh_dir and os.path.join(gh_dir, "geckodriver")) or "/snap/bin/geckodriver")
        self.port = free_port()
        self.proc = subprocess.Popen([exe, "--port", str(self.port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", self.port), timeout=0.2).close(); break
            except OSError:
                time.sleep(0.2)
        caps = {"capabilities": {"alwaysMatch": {"moz:firefoxOptions": {"args": ["-headless", "--width=400", "--height=900"]}}}}
        self.sid = self._req("POST", "/session", caps)["sessionId"]

    def _req(self, method, path, body=None):
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method,
                                   data=json.dumps(body).encode() if body is not None else None,
                                   headers={"Content-Type": "application/json"})
        try:
            return json.loads(urllib.request.urlopen(r, timeout=120).read())["value"]
        except urllib.error.HTTPError as e:
            raise RuntimeError(e.read().decode()[:500]) from None

    def go(self, url):
        self._req("POST", f"/session/{self.sid}/url", {"url": url})

    def js(self, script, *args):
        return self._req("POST", f"/session/{self.sid}/execute/sync", {"script": script, "args": list(args)})

    def wait(self, script, timeout=10):
        end = time.time() + timeout
        while time.time() < end:
            v = self.js(script)
            if v:
                return v
            time.sleep(0.1)
        raise AssertionError(f"timed out waiting for: {script}")

    def close(self):
        try:
            self._req("DELETE", f"/session/{self.sid}")
        finally:
            self.proc.kill()


SUBJ = "return document.querySelector('.ticket .subj')?.textContent"
GUESS = "const i=document.getElementById('guessInput'); i.value=arguments[0]; document.getElementById('btnGuess').click();"


def main():
    port = free_port()
    srv = make_server(port, quiet=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}/"
    index = json.loads((ROOT / "site/packs/index.json").read_text())
    packs = {m["id"]: json.loads((ROOT / "site/packs" / m["file"]).read_text()) for m in index}
    b = Browser()
    failures = 0

    def check(ok, label):
        nonlocal failures
        print(f"{'ok  ' if ok else 'FAIL'} {label}")
        failures += 0 if ok else 1

    try:
        # first visit: disclaimer → I understand → How to play; footer link reopens it
        b.go(base)
        b.wait(SUBJ)
        b.wait("return document.getElementById('dlgDisclaimer').open")
        text = b.js("return document.getElementById('disclaimerBody').innerText").lower()
        assert not b.js("return document.getElementById('dlgHelp').open"), "help should wait for the disclaimer"
        b.js("document.getElementById('btnAccept').click()")
        assert b.js("return document.getElementById('dlgHelp').open"), "help should open after the disclaimer"
        b.js("document.getElementById('dlgHelp').close()")
        b.go(base); b.wait(SUBJ)
        assert not b.js("return document.getElementById('dlgDisclaimer').open || document.getElementById('dlgHelp').open")
        b.js("document.getElementById('btnDisclaimer').click()")
        reopened = b.js("return document.getElementById('dlgDisclaimer').open")
        b.js("document.getElementById('dlgDisclaimer').close()")
        check("ai-generated" in text and "no rights reserved" in text and reopened,
              "disclaimer (AI-generated, no rights reserved) → help; footer reopens")
        assert b.js("return getComputedStyle(document.body).backgroundColor !== 'rgba(0, 0, 0, 0)'"), "stylesheet not applied (CSP?)"

        for pid, pack in packs.items():
            today_no = (datetime.date.today() - datetime.date.fromisoformat(pack["start_date"])).days + 1
            n = min(today_no, len(pack["cases"]))          # playable days: day 1 .. today
            # every playable day renders: start at day 1, step with "Next day" until today
            b.go(f"{base}?pack={pid}&day=1"); b.wait(SUBJ)
            bad = b.js("""
                const subjects = arguments[0], bad = [];
                for (let d = 1; d <= subjects.length; d++) {
                  const s = document.querySelector('.ticket .subj').textContent;
                  if (s !== subjects[d - 1]) bad.push(d);
                  if (d === subjects.length) break;
                  const next = document.getElementById('btnNextDay');
                  if (!document.getElementById('modeBar').hidden && !next.hidden) next.click();
                  else { document.getElementById('btnMenu').click();
                         document.querySelector(`#days a[data-day="${d + 1}"]`).click(); }
                }
                return bad;""", [c["subj"] for c in pack["cases"][:n]])
            check(not bad, f"{pid}: all {n} playable days render{'' if not bad else f' (wrong: {bad[:5]})'}")
            # future days are not playable: a link to tomorrow opens today
            b.go(f"{base}?pack={pid}&day={today_no + 1}"); b.wait(SUBJ)
            check(b.js(SUBJ) == pack["cases"][today_no - 1]["subj"] and b.js("return document.getElementById('modeBar').hidden"),
                  f"{pid}: future day link opens today instead")

            # button sets: a ticket from each set shows exactly that set's buttons
            if pack.get("action_sets"):
                for sname, acts in pack["action_sets"].items():
                    i = next((i for i, c in enumerate(pack["cases"][:n]) if c.get("set", pack["default_set"]) == sname), None)
                    if i is None:
                        continue
                    b.go(f"{base}?pack={pid}&day={i + 1}"); b.wait(SUBJ)
                    shown = set(b.js("return [...document.querySelectorAll('#actions button[data-a]')].map(x => x.dataset.a)"))
                    check(shown == {a["id"] for a in acts}, f"{pid}: '{sname}' tickets show the {sname} buttons")

            # table findings render as tables
            rich = next(((i, k) for i, c in enumerate(pack["cases"][:n]) for k, v in c["c"].items() if isinstance(v, dict)), None)
            if rich:
                i, k = rich
                b.go(f"{base}?pack={pid}&day={i + 1}"); b.wait(SUBJ)
                b.js(f"document.querySelector('button[data-a=\"{k}\"]').click()")
                check(b.js("return !!document.querySelector('#log .clue-table tbody tr')"), f"{pid}: table finding renders")

            # today's game: key clues, a truly wrong guess (unlocks a finding for free), then the answer
            b.go(f"{base}?pack={pid}"); b.wait(SUBJ)
            subj = b.js(SUBJ)
            case = next(c for c in pack["cases"] if c["subj"] == subj)
            for k in case.get("key", []):
                b.js(f"document.querySelector('button[data-a=\"{k}\"]').click()")
            before = b.js("return document.querySelectorAll('#log .entry').length")
            correct = {case["dx"], *case.get("accept", [])}
            wrong = next(d for d in pack["diagnoses"] if d not in correct)
            b.js(GUESS, pack["diagnoses"][wrong]["name"])
            unlocked = b.js("return document.querySelectorAll('#log .entry').length") - before
            can_unlock = bool(set(case["c"]) - set(case.get("key", [])))
            meter = b.js("return document.querySelector('#meter b').textContent")
            check(unlocked == (1 if can_unlock else 0) and meter == str(len(case.get("key", []))),
                  f"{pid}: wrong guess unlocks a free finding")
            b.js(GUESS, pack["diagnoses"][case["dx"]]["name"])
            text = b.js("return document.getElementById('resultCard').innerText")
            check("Ticket resolved" in text and f"you saw {len(case.get('key', []))} of" in text, f"{pid}: today's ticket solved")
            b.js("document.getElementById('btnStats').click()")
            bars = b.js("return [...document.querySelectorAll('#dist i')].filter(i => i.style.width).length")
            b.js("document.getElementById('dlgStats').close()")
            check(bars == 12 and b.js("return document.documentElement.scrollWidth <= innerWidth"),
                  f"{pid}: stats render, no sideways scroll")

            # result card offers the most recent unplayed past day
            prev = b.js("const x=document.querySelector('#resultCard [data-do=prev]'); return x ? +x.dataset.day : 0")
            if prev:
                b.js("document.querySelector('#resultCard [data-do=prev]').click()")
                check(b.js(SUBJ) == pack["cases"][prev - 1]["subj"] and not b.js("return document.getElementById('modeBar').hidden"),
                      f"{pid}: 'Play day #{prev}' opens that past day")
                b.js("document.getElementById('btnToday').click()")
                check(b.js("return document.getElementById('modeBar').hidden"), f"{pid}: Today button returns to today")

            # days menu: today's tile solved, every ticket listed by month
            b.js("document.getElementById('btnMenu').click()")
            info = b.js("""return { today: document.querySelector('#days a.today')?.className || '',
                                    tiles: document.querySelectorAll('#days a.day').length,
                                    months: document.querySelectorAll('#days h4').length }""")
            latest = b.js("const x=document.getElementById('btnLatestUnplayed'); return x.hidden ? 0 : +x.dataset.day")
            b.js("document.getElementById('dlgMenu').close()")
            check(latest == (prev or 0), f"{pid}: menu offers latest unplayed day (#{latest})")
            check("won" in info["today"] and info["tiles"] == n and info["months"] >= 1,
                  f"{pid}: days menu ({info['tiles']} days in {info['months']} months, today solved)")

            # persistence
            b.go(f"{base}?pack={pid}"); b.wait(SUBJ)
            check(not b.js("return document.getElementById('resultCard').hidden"), f"{pid}: today's result persists")

        # accepted alternative answer and near-miss hint
        hd = packs["helpdesk"]
        hd_today = (datetime.date.today() - datetime.date.fromisoformat(hd["start_date"])).days + 1
        i = next(i for i, c in enumerate(hd["cases"][:hd_today - 1]) if c.get("accept"))
        b.go(f"{base}?pack=helpdesk&day={i + 1}"); b.wait(SUBJ)
        b.js(GUESS, hd["diagnoses"][hd["cases"][i]["accept"][0]]["name"])
        check("also correct" in b.js("return document.getElementById('resultCard').innerText"), "accepted alternative answer")
        i = next(i for i, c in enumerate(hd["cases"][:hd_today - 1]) if c.get("near"))
        b.go(f"{base}?pack=helpdesk&day={i + 1}"); b.wait(SUBJ)
        b.js(GUESS, hd["diagnoses"][next(iter(hd["cases"][i]["near"]))]["name"])
        check(b.js("return !!document.querySelector('#guesses .g.orange') && !!document.querySelector('#guesses .hintline')"),
              "near-miss hint")

        # merged duplicate root causes: a saved game that guessed the retired id counts as correct
        old_id, new_id = next((a, t) for a, t in hd.get("aliases", {}).items()
                              if any(c["dx"] == t for c in hd["cases"][:hd_today - 1]))
        d = next(i for i, c in enumerate(hd["cases"][:hd_today - 1]) if c["dx"] == new_id) + 1
        saved = {str(d): {"cid": hd["cases"][d - 1]["id"], "used": [], "free": [], "guesses": [old_id, new_id],
                          "unlocks": [None, None], "done": True, "won": True}}
        b.js("localStorage.setItem('ticketdle:v2:helpdesk:days', arguments[0])", json.dumps(saved))
        b.go(f"{base}?pack=helpdesk&day={d}"); b.wait(SUBJ)
        rows = b.js("return [...document.querySelectorAll('#guesses .g')].map(g => g.className)")
        check(rows == ["g green"], f"saved guess with retired id '{old_id}' shows as one correct answer ({rows})")

        # a ticket that moved to another day takes its saved game along, without disturbing other days
        cs = hd["cases"]
        game = lambda i: {"cid": cs[i]["id"], "used": [], "free": [], "guesses": [cs[i]["dx"]], "unlocks": [], "done": True, "won": True}
        b.js("localStorage.setItem('ticketdle:v2:helpdesk:days', arguments[0])", json.dumps({"3": game(4), "5": game(2), "7": game(6), "9": game(10)}))
        b.go(f"{base}?pack=helpdesk&day=2"); b.wait(SUBJ)
        got = b.js("return JSON.parse(localStorage.getItem('ticketdle:v2:helpdesk:days'))")
        check({k: v["cid"] for k, v in got.items()} == {str(i + 1): cs[i]["id"] for i in (2, 4, 6, 10)},
              f"saved games follow tickets that moved ({sorted(got)})")

        # search: synonyms, word forms, grouped browse, empty state
        def search(q):
            return b.js("const i=document.getElementById('guessInput'); i.focus(); i.value=arguments[0]; i.dispatchEvent(new Event('input'));"
                        "return [...document.querySelectorAll('#sugg [data-i]')].map(d => d.firstChild.textContent)", q)
        b.go(f"{base}?pack=helpdesk&day=2"); b.wait(SUBJ)
        ok = all(search(q) for q in ["disk failure", "failure drive", "bsod", "locked", "dns"])
        heads = b.js("const i=document.getElementById('guessInput'); i.value=''; i.dispatchEvent(new Event('input')); return document.querySelectorAll('#sugg h4').length")
        nomatch = b.js("const i=document.getElementById('guessInput'); i.value='zzzz'; i.dispatchEvent(new Event('input')); return !!document.querySelector('#sugg .empty')")
        check(ok and heads == len(hd["categories"]) and nomatch, "search (synonyms, stems, grouped browse, empty state)")

        # old links still work: ?case=N is day N, removed packs redirect
        b.go(f"{base}?pack=aplus&case=3"); b.wait(SUBJ)
        check(b.js(SUBJ) == hd["cases"][2]["subj"], "old ?pack=aplus&case=3 link opens Helpdesk day 3")

        # pack switching from the menu
        b.go(base); b.wait(SUBJ)
        other = index[-1]
        b.js("document.getElementById('btnMenu').click(); document.querySelector(`#menuPacks [data-pack='${arguments[0]}']`).click();", other["id"])
        b.wait(f"return document.getElementById('subtitle').textContent.startsWith({json.dumps(other['title'])})")
        check(True, "menu pack switch")
    finally:
        b.close()
        srv.shutdown()
    print("PASS" if not failures else f"{failures} FAILURE(S)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
