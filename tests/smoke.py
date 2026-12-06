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
        assert b.js("return document.getElementById('dlgHelp').open"), "help dialog should open on first visit"
        assert b.js("return getComputedStyle(document.body).backgroundColor !== 'rgba(0, 0, 0, 0)'"), "stylesheet not applied (CSP?)"

        for meta in index:
            pack = json.loads((ROOT / "site/packs" / meta["file"]).read_text())
            # every case renders
            for i, case in enumerate(pack["cases"], 1):
                b.go(f"{base}?pack={meta['id']}&case={i}")
                subj = b.wait("return document.querySelector('.ticket .subj')?.textContent")
                if subj != case["subj"]:
                    print(f"FAIL {meta['id']} case {i}: rendered {subj!r}"); failures += 1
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
            wrong = next(d for d in pack["diagnoses"] if d != case["dx"])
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
            # menu → browse → ticket 2
            b.js("document.getElementById('btnMenu').click(); document.getElementById('btnBrowse').click(); document.querySelectorAll('#browseList a')[1].click();")
            if b.js("return document.querySelector('.ticket .subj').textContent") != pack["cases"][1]["subj"]:
                print(f"FAIL {meta['id']}: browse link did not open ticket 2"); failures += 1
            # persistence of today's game
            b.go(f"{base}?pack={meta['id']}")
            b.wait("return document.querySelector('.ticket .subj')")
            if b.js("return document.getElementById('resultCard').hidden"):
                print(f"FAIL {meta['id']}: daily result not persisted"); failures += 1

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
