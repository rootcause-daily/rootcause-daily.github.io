#!/usr/bin/env python3
"""Browser smoke test: loads every case of every pack in headless Firefox, served with the
production CSP, and plays one full daily game per pack.

Needs: Firefox + geckodriver on PATH (or GECKODRIVER=/path). Standard library only.
  python3 tests/smoke.py
"""
import json, os, shutil, socket, subprocess, sys, threading, time, urllib.error, urllib.request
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
            return json.loads(urllib.request.urlopen(r, timeout=60).read())["value"]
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


def main():
    port = free_port()
    srv = make_server(port, quiet=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}/"
    index = json.loads((ROOT / "site/packs/index.json").read_text())
    b = Browser()
    failures = 0
    try:
        # Fresh profile: first visit shows help.
        b.go(base)
        b.wait("return document.querySelector('.ticket .subj')")
        # first visit: disclaimer (site/disclaimer.html) → I understand → How to play
        b.wait("return document.getElementById('dlgDisclaimer').open")
        assert not b.js("return document.getElementById('dlgHelp').open"), "help should wait for the disclaimer"
        assert "fictional" in b.js("return document.getElementById('disclaimerBody').innerText").lower(), "disclaimer text not loaded"
        b.js("document.getElementById('btnAccept').click()")
        assert b.js("return document.getElementById('dlgHelp').open"), "help dialog should open after the disclaimer"
        b.js("document.getElementById('dlgHelp').close()")
        b.go(base); b.wait("return document.querySelector('.ticket .subj')")
        assert not b.js("return document.getElementById('dlgDisclaimer').open || document.getElementById('dlgHelp').open"), "should not reappear"
        b.js("document.getElementById('btnDisclaimer').click()")
        assert b.js("return document.getElementById('dlgDisclaimer').open"), "footer link should reopen the disclaimer"
        b.js("document.getElementById('dlgDisclaimer').close()")
        print("ok   disclaimer → help on first visit, footer link")
        assert b.js("return getComputedStyle(document.body).backgroundColor !== 'rgba(0, 0, 0, 0)'"), "stylesheet not applied (CSP?)"

        for meta in index:
            pack = json.loads((ROOT / "site/packs" / meta["file"]).read_text())
            # every case renders (in-page via the menu's ticket list: fast even for 365+ tickets)
            b.go(f"{base}?pack={meta['id']}&case=1")
            b.wait("return document.querySelector('.ticket .subj')")
            rendered = b.js("""
                const out = [];
                for (let i = 0; ; i++) {
                  document.getElementById('btnMenu').click();
                  const a = document.querySelectorAll('#ticketList a[data-case]:not([data-daily])')[i];
                  if (!a) { document.getElementById('dlgMenu').close(); break; }
                  const idx = +a.dataset.case; a.click();
                  out.push([idx, document.querySelector('.ticket .subj').textContent]);
                }
                return out;""")
            bad = [(i, t) for i, t in rendered if t != pack["cases"][i]["subj"]]
            if bad or len(rendered) < len(pack["cases"]) - 1:
                print(f"FAIL {meta['id']}: {len(bad)} cases rendered wrong, {len(rendered)} checked"); failures += 1
            # packet-capture / table findings render as tables
            rich = next(((i, k) for i, c in enumerate(pack["cases"]) for k, v in c["c"].items() if isinstance(v, dict)), None)
            if rich:
                i, k = rich
                b.go(f"{base}?pack={meta['id']}&case={i + 1}"); b.wait("return document.querySelector('.ticket .subj')")
                b.js(f"document.querySelector('button[data-a=\"{k}\"]').click()")
                if not b.js("return !!document.querySelector('#log .clue-table tbody tr')"):
                    print(f"FAIL {meta['id']}: table finding did not render"); failures += 1
            # full daily game: key clues, one wrong guess (must unlock a free finding), right guess
            b.go(f"{base}?pack={meta['id']}")
            b.wait("return document.querySelector('.ticket .subj')")
            subj = b.js("return document.querySelector('.ticket .subj').textContent")
            case = next(c for c in pack["cases"] if c["subj"] == subj)
            for k in case.get("key", []):
                b.js(f"document.querySelector('button[data-a=\"{k}\"]').click()")
            guess = "const i=document.getElementById('guessInput'); i.value=arguments[0]; document.getElementById('btnGuess').click();"
            count = "return document.querySelectorAll('#log .entry').length"
            before = b.js(count)
            correct = {case["dx"], *case.get("accept", [])}
            wrong = next(d for d in pack["diagnoses"] if d not in correct)
            b.js(guess, pack["diagnoses"][wrong]["name"])
            can_unlock = len(set(case["c"]) - set(case.get("key", []))) > 0
            unlocked = b.js(count) - before
            clue_meter = b.js("return document.querySelector('#meter b').textContent")
            if unlocked != (1 if can_unlock else 0) or clue_meter != str(len(case.get("key", []))):
                print(f"FAIL {meta['id']}: wrong guess unlocked {unlocked} findings, clue meter {clue_meter}"); failures += 1
            if can_unlock and not b.js("return !!document.querySelector('#guesses .unlock')"):
                print(f"FAIL {meta['id']}: unlocked finding not shown under the guess"); failures += 1
            b.js(guess, pack["diagnoses"][case["dx"]]["name"])
            text = b.js("return document.getElementById('resultCard').innerText")
            ok = "Ticket resolved" in text and "Key evidence" in text and f"you saw {len(case.get('key', []))} of" in text
            b.js("document.getElementById('btnStats').click()")
            bars = b.js("return [...document.querySelectorAll('#dist i')].filter(i => i.style.width).length")
            no_hscroll = b.js("return document.documentElement.scrollWidth <= innerWidth")
            print(f"{'ok  ' if ok and bars and no_hscroll else 'FAIL'} {meta['id']}: {len(pack['cases'])} cases render, daily game played (stats bars={bars}, no h-scroll={no_hscroll})")
            failures += 0 if ok and bars and no_hscroll else 1
            b.js("document.getElementById('dlgStats').close()")
            # menu: today's tile shows solved; past day opens with the mode bar; back to today
            b.js("document.getElementById('btnMenu').click()")
            tiles = b.js("return [...document.querySelectorAll('#archive .day')].map(d => d.className)")
            if not tiles or "won" not in tiles[0]:
                print(f"FAIL {meta['id']}: archive tiles {tiles[:2]}"); failures += 1
            b.js("document.querySelector('#archive .day:last-child').click()")
            if b.js("return document.getElementById('modeBar').hidden") or "#1 " not in b.js("return document.getElementById('subtitle').textContent"):
                print(f"FAIL {meta['id']}: past ticket #1 did not open"); failures += 1
            b.js("document.getElementById('btnToday').click()")
            if not b.js("return document.getElementById('modeBar').hidden"):
                print(f"FAIL {meta['id']}: back-to-today failed"); failures += 1
            # menu → ticket list → a (non-daily) ticket opens in practice
            b.js("document.getElementById('btnMenu').click()")
            idx = b.js("const a=document.querySelector('#ticketList a[data-case]:not([data-daily])'); a.click(); return +a.dataset.case")
            if b.js("return document.querySelector('.ticket .subj').textContent") != pack["cases"][idx]["subj"]:
                print(f"FAIL {meta['id']}: ticket list did not open ticket {idx + 1}"); failures += 1
            # persistence of today's game
            b.go(f"{base}?pack={meta['id']}")
            b.wait("return document.querySelector('.ticket .subj')")
            if b.js("return document.getElementById('resultCard').hidden"):
                print(f"FAIL {meta['id']}: daily result not persisted"); failures += 1

        guess_js = "const i=document.getElementById('guessInput'); i.value=arguments[0]; document.getElementById('btnGuess').click();"
        def case_of(pack_id, dx):
            p = json.loads((ROOT / f"site/packs/{pack_id}.json").read_text())
            return p, next(i for i, c in enumerate(p["cases"]) if c["dx"] == dx)

        # accepted alternative answer: a failed disk solves the degraded-RAID ticket
        p, i = case_of("helpdesk", "raid_degraded")
        b.go(f"{base}?pack=helpdesk&case={i + 1}"); b.wait("return document.querySelector('.ticket .subj')")
        b.js(guess_js, p["diagnoses"]["failed_disk"]["name"])
        text = b.js("return document.getElementById('resultCard').innerText")
        ok = "Ticket resolved" in text and "also correct" in text
        print(f"{'ok  ' if ok else 'FAIL'} accepted alternative answer"); failures += 0 if ok else 1

        # near miss: symptom, not cause → orange + hint, game continues
        p, i = case_of("linux", "deleted_open")
        b.go(f"{base}?pack=linux&case={i + 1}"); b.wait("return document.querySelector('.ticket .subj')")
        b.js(guess_js, p["diagnoses"]["disk_full"]["name"])
        ok = b.js("return !!document.querySelector('#guesses .g.orange') && !!document.querySelector('#guesses .hintline') && document.getElementById('resultCard').hidden")
        print(f"{'ok  ' if ok else 'FAIL'} near-miss hint"); failures += 0 if ok else 1

        # search: synonyms, word forms, ranking, grouped browse when empty
        def search(q):
            return b.js("const i=document.getElementById('guessInput'); i.focus(); i.value=arguments[0]; i.dispatchEvent(new Event('input'));"
                        "return [...document.querySelectorAll('#sugg [data-i]')].map(d => d.firstChild.textContent)", q)
        b.go(f"{base}?pack=helpdesk&case=1"); b.wait("return document.querySelector('.ticket .subj')")
        checks = {"disk failure": "Failed / failing hard drive", "failure drive": "Failed / failing hard drive",
                  "bsod": "Bad driver update", "locked": "Account locked out", "dns": None}
        for q, want in checks.items():
            got = search(q)
            good = bool(got) and (want is None or want in got[:2])
            if not good: print(f"FAIL search {q!r}: {got[:4]}"); failures += 1
        heads = b.js("const i=document.getElementById('guessInput'); i.value=''; i.dispatchEvent(new Event('input')); return document.querySelectorAll('#sugg h4').length")
        ncat = len(json.loads((ROOT / "site/packs/helpdesk.json").read_text())["categories"])
        nomatch = b.js("const i=document.getElementById('guessInput'); i.value='zzzz'; i.dispatchEvent(new Event('input')); return !!document.querySelector('#sugg .empty')")
        ok = heads == ncat and nomatch
        print(f"{'ok  ' if ok else 'FAIL'} search (synonyms, stems, grouped browse: {heads}/{ncat} headers, empty state)"); failures += 0 if ok else 1

        # "Next new ticket" never repeats and never serves today's daily, until the pack is used up
        p = json.loads((ROOT / "site/packs/aplus.json").read_text())
        b.go(f"{base}?pack=aplus"); b.wait("return document.querySelector('.ticket .subj')")
        today = b.js("return document.querySelector('.ticket .subj').textContent")
        seen_subj, repeats = set(), 0
        for _ in range(len(p["cases"]) - 1):
            b.js("document.getElementById('btnMenu').click(); document.getElementById('btnNextNew').click();")
            subj = b.js("return document.querySelector('.ticket .subj').textContent")
            if subj in seen_subj or subj == today: repeats += 1
            seen_subj.add(subj)
            c = next(c for c in p["cases"] if c["subj"] == subj)
            b.js(guess_js, p["diagnoses"][c["dx"]]["name"])
        b.js("document.getElementById('btnMenu').click()")
        progress = b.js("return document.getElementById('ticketsProgress').textContent")
        ok = repeats == 0 and progress.startswith(f"{len(seen_subj) + 1} of {len(p['cases'])} solved")  # + today's daily, solved earlier
        print(f"{'ok  ' if ok else 'FAIL'} next-new: {len(seen_subj)} distinct tickets, {repeats} repeats, menu says {progress!r}"); failures += 0 if ok else 1
        b.js("document.getElementById('dlgMenu').close()")

        # pack switching from the menu
        b.go(base); b.wait("return document.querySelector('.ticket .subj')")
        other = index[0]
        b.js("document.getElementById('btnMenu').click(); document.querySelector(`#menuPacks [data-pack='${arguments[0]}']`).click();", other["id"])
        b.wait(f"return document.getElementById('subtitle').textContent.startsWith({json.dumps(other['title'])})")
        print("ok   menu pack switch")
    finally:
        b.close()
        srv.shutdown()
    print("PASS" if not failures else f"{failures} FAILURE(S)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
