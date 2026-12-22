#!/usr/bin/env python3
"""Plays whole games of Ballyhoo with real browsers, the way people would: scan in, tap, hold, vote.

    python3 Tools/play.py eights 4 [--url http://localhost:8080] [--webkit] [--shots folder] [--seed 1]

Without --url it starts Tools/dev.mjs itself. One phone is the host's. Along the way one phone
reloads, one leaves and comes back in a new browser to take its seat back, and in Fictionary and
Crazy Eights someone arrives late and gets dealt in. One Crazy Eights player flicks cards up
instead of tapping Play. With --bots n the host adds that many computer players first.
"""
import argparse, atexit, json, os, random, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser(); ap.add_argument("game"); ap.add_argument("players", nargs="?", type=int, default=4)
ap.add_argument("--url"); ap.add_argument("--webkit", action="store_true"); ap.add_argument("--shots"); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--wide", action="store_true"); ap.add_argument("--bots", type=int, default=0)
a = ap.parse_args(); random.seed(a.seed); G = a.game
if not a.url:
    port = str(8100 + os.getpid() % 800); a.url = f"http://127.0.0.1:{port}"
    srv = subprocess.Popen(["node", os.path.join(os.path.dirname(__file__), "dev.mjs")], env={**os.environ, "PORT": port}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); atexit.register(srv.kill); time.sleep(1)
def get(p): return json.loads(urllib.request.urlopen(a.url + p, timeout=10).read())
def host(**m): return json.loads(urllib.request.urlopen(urllib.request.Request(a.url + "/host", json.dumps(m).encode()), timeout=10).read())
NAMES = ["Kyle", "Jess", "Marcus", "Dana", "Theo", "Amanda", "Wu", "Priya", "Sam", "Lena", "Christopher", "Bo"][: a.players]
OPTS = {"eights": {"hands": 1}, "liars": {"dice": 3, "wild": True}, "moonrise": {"talk": 120, "reveal": True}, "fictionary": {"rounds": 3, "write": 60}, "oddone": {"rounds": 3, "talk": 30, "play": "mix"}, "zingers": {"rounds": 1, "write": 60}}[G]
TITLES = {'eights': 'Crazy Eights', 'liars': 'Liar', 'moonrise': 'Moonrise', 'fictionary': 'Fictionary', 'oddone': 'Odd One Out', 'zingers': 'Zingers'}
errors, shots = [], set()
def shot(pg, name, once=True):
    if not a.shots or (once and name in shots): return
    shots.add(name); os.makedirs(a.shots, exist_ok=True); pg.screenshot(path=f"{a.shots}/{name}.png")

with sync_playwright() as p:
    b = p.webkit.launch() if a.webkit else p.chromium.launch(executable_path=os.environ.get("CHROME") or ("/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None))
    size = {"width": 951, "height": 669} if a.wide else {"width": 390, "height": 844}
    def phone(name, path="/", show=True):
        c = b.new_context(viewport=size, has_touch=True, device_scale_factor=2 if a.shots else 1)
        # Most phones keep their hand showing so the test can tap. One keeps it hidden and flicks.
        if show: c.add_init_script("try{localStorage.setItem('bh-show','1')}catch(e){}")
        pg = c.new_page(); pg.set_default_timeout(15000)
        pg.on("pageerror", lambda e: errors.append(f"{name}: {e}")); pg.goto(a.url + path); return pg
    tv = b.new_page(viewport={"width": 1920, "height": 1080}); tv.on("pageerror", lambda e: errors.append(f"TV: {e}")); tv.goto(a.url + "/tv")
    ph = {}
    for i, name in enumerate(NAMES):
        pg = ph[name] = phone(name, "/hostpage" if i == 0 else "/", show=not (G == "eights" and i == 1))
        pg.wait_for_selector("#jform")
        if i == 2: pg.fill("#name", NAMES[1]); pg.click("#jform .btn.go"); pg.wait_for_selector("#jnote:not([hidden])")  # a name that's taken
        pg.fill("#name", name); pg.click("#jform .btn.go"); pg.wait_for_selector("#hostroom:not([hidden])" if i == 0 else "#room:not([hidden])")
    k = ph[NAMES[0]]
    for i in range(a.bots): k.click("#hostroom button:has-text('Add a computer player')"); time.sleep(.25)
    if a.bots and sum(1 for pl in get("/state")["players"] if pl.get("bot")) != a.bots: errors.append("the computer players didn't all join")
    time.sleep(.6); shot(tv, "tv-lobby"); shot(k, "host-lobby")
    k.click(f"#hostroom .game:has-text('{TITLES[G]}')")
    assert host(t="setup", game=G, options=OPTS)["ok"]
    time.sleep(.4); k.click("#hostroom .btn.go")
    try:
        k.wait_for_selector("#teach:not([hidden])", timeout=5000); time.sleep(5.5); shot(tv, "tv-teach"); shot(ph[NAMES[-1]], "phone-teach"); k.click("#hostbar button:has-text('Skip lesson')")
    except Exception: pass

    def S(pg):
        try: return pg.evaluate("() => S")
        except Exception: return None
    late = None; steps = 0; reloaded = rejoined = False; start = time.time()
    while True:
        st = get("/state")
        if st["phase"] == "over": break
        if time.time() - start > 420: raise SystemExit("Timed out\n" + json.dumps(st)[:2000])
        steps += 1; g = st.get("g") or {}
        stage = g.get("stage", st["phase"]) + ("-act" if g.get("act") else "")
        shot(tv, f"tv-{stage}")
        # Someone shows up late and gets dealt in later.
        if steps == 25 and G in ("eights", "fictionary", "oddone", "zingers") and len(NAMES) + a.bots < 12:
            late = phone("Late"); late.wait_for_selector("#jform"); late.fill("#name", "Late"); late.click("#jform .btn.go"); late.wait_for_selector("#watch:not([hidden])"); shot(late, "phone-late"); ph["Late"] = late
        # One phone reloads, and another loses its page and takes the seat back.
        if steps == 15 and not reloaded: reloaded = True; ph[NAMES[-1]].reload(); ph[NAMES[-1]].wait_for_selector("#play:not([hidden]), #watch:not([hidden]), #hostroom:not([hidden]), #room:not([hidden])")
        if steps == 35 and not rejoined and len(NAMES) > 2:
            rejoined = True; name = NAMES[2]; ph[name].context.close(); time.sleep(1.2)
            pg = phone(name + " again"); pg.wait_for_selector(f"#seats button:has-text('{name}')"); pg.click(f"#seats button:has-text('{name}')"); pg.wait_for_selector("#play:not([hidden]), #watch:not([hidden])"); ph[name] = pg
        for name, pg in list(ph.items()):
            s = S(pg)
            if not s or not s.get("playing") or not s.get("g"): continue
            g, me = s["g"], s["you"]
            try:
                if G == "eights" and g["stage"] == "play" and g["turn"] == me:
                    shot(pg, "phone-eights-turn"); fits = g.get("fits") or []
                    if fits and random.random() < .9:
                        c = random.choice(fits); i = g["mine"].index(c)
                        # The middle of the strip of that card that shows, where a finger would go.
                        box = pg.locator("#hand").bounding_box(); f = pg.evaluate("() => { const e = GAMES.eights; return [e.x0, e.step, e.cw, e.cards.length]; }")
                        x = box["x"] + f[0] + i * f[1] + (f[2] / 2 if i == f[3] - 1 or not f[1] else f[1] / 2); y = box["y"] + box["height"] - 90
                        if name == NAMES[min(1, len(NAMES) - 1)]:  # This one holds, slides and flicks.
                            pg.mouse.move(x, y); pg.mouse.down(); time.sleep(.15); shot(pg, "phone-eights-peek"); pg.mouse.move(x, y - 50, steps=3); pg.mouse.move(x, y - 140, steps=3); pg.mouse.up()
                        else:
                            pg.mouse.click(x, y); pg.click("#eplay")
                        if c % 13 + 1 == 8:
                            try: pg.wait_for_selector("#sheet:not([hidden])", timeout=4000)
                            except Exception: raise RuntimeError(f"no suit sheet for card {c} (index {i}), page picked {pg.evaluate('() => GAMES.eights.sel')}, toast: {pg.evaluate('() => document.getElementById(\"toast\").textContent')}")
                            shot(pg, "phone-eights-suit"); pg.click(f"#sheet .suits button >> nth={random.randrange(4)}")
                    elif not g["drew"]: pg.click("#edraw")
                    else: pg.click("#eb button:has-text('Pass')")
                    time.sleep(.25)
                if G == "liars":
                    if g["stage"] == "roll" and not g.get("rolledMine") and g["left"].get(me): pg.click("#cup"); time.sleep(.2)
                    if g["stage"] == "bid" and g["turn"] == me:
                        shot(pg, "phone-liars-bid")
                        if g["bid"] and random.random() < .35: pg.click("#lb .btn.bad")
                        else:
                            if random.random() < .4: pg.click("#lb button[aria-label='More']")
                            btn = pg.locator("#lb .btn.go")
                            if btn.is_enabled(): btn.click()
                            else: pg.click("#lb .btn.bad")
                        time.sleep(.3)
                    if g["stage"] == "reveal": shot(pg, "phone-liars-reveal")
                if G == "moonrise" and g.get("me"):
                    m = g["me"]
                    if g["stage"] == "roles" and not m.get("ready"):
                        if name == NAMES[1]:
                            box = pg.locator(".roleback").bounding_box(); pg.mouse.move(box["x"] + 100, box["y"] + 100); pg.mouse.down(); time.sleep(.3); shot(pg, "phone-moonrise-role"); pg.mouse.up()
                        shot(pg, "phone-moonrise-roles"); pg.click("#mb .btn.go")
                    if g["stage"] == "night" and m["alive"] and not m.get("pick"):
                        pg.click(f"#mb .pick >> nth={random.randrange(len(g['alive']) - 1)}"); shot(pg, "phone-moonrise-night")
                    if g["stage"] == "day" and m["alive"] and not m.get("ready") and random.random() < .3: shot(pg, "phone-moonrise-day"); pg.click("#mb .btn")
                    if g["stage"] == "vote" and m["alive"] and not m.get("vote"): pg.click(f"#mb .pick >> nth={random.randrange(len(g['alive']))}"); shot(pg, "phone-moonrise-vote")
                    if not m["alive"]: shot(pg, "phone-moonrise-ghost")
                if G == "oddone" and g.get("me"):
                    m = g["me"]
                    act = "-act" if g.get("act") else ""
                    if m.get("outsider") and (m.get("secret") is not None or m.get("task")): errors.append("the odd one out was told the word or task")
                    if g["stage"] == "deal" and not m.get("ready"):
                        if name == NAMES[1] or (act and m.get("outsider")) or (act and name == NAMES[0]):
                            box = pg.locator(".roleback").bounding_box(); pg.mouse.move(box["x"] + 100, box["y"] + 100); pg.mouse.down(); time.sleep(.3); shot(pg, "phone-oddone-card-" + ("odd" if m.get("outsider") else "word") + act); pg.mouse.up()
                        shot(pg, "phone-oddone-deal" + act); pg.click("#ob .btn.go")
                    if g["stage"] in ("count", "show"): shot(pg, "phone-oddone-" + g["stage"])
                    if act and g["stage"] == "talk": shot(pg, "phone-oddone-talk-act")
                    if g["stage"] == "clues" and g["speaker"] == me and random.random() < .5: shot(pg, "phone-oddone-clue"); pg.click("#ob .btn.go")
                    if g["stage"] == "talk" and not m.get("ready") and random.random() < .3: shot(pg, "phone-oddone-talk"); pg.click("#ob .btn")
                    if g["stage"] == "vote" and not m.get("vote"): pg.click(f"#ob .pick >> nth={random.randrange(len(g['seats']) - 1)}"); shot(pg, "phone-oddone-vote")
                    if g["stage"] == "guess" and m.get("outsider"): shot(pg, "phone-oddone-guess"); pg.click(f"#ob .words button >> nth={random.randrange(16)}")
                    if g["stage"] == "result": shot(pg, "phone-oddone-result" + act)
                if G == "zingers" and g.get("me"):
                    m = g["me"]
                    if g["stage"] in ("write", "final") and pg.locator("#zb textarea.zing").count():
                        if random.random() < .3: pg.click("#zb button:has-text('Get an idea')"); time.sleep(.3)
                        else: pg.locator("#zb textarea.zing").first.fill(random.choice(["A goose in a tiny hat", "My uncle's casserole", "Way too many ducks", "Lukewarm regret"]) + " " + name.lower())
                        shot(pg, "phone-zingers-" + g["stage"]); pg.locator("#zb .btn.go").first.click(); time.sleep(.2)
                    if g["stage"] == "vote" and not m.get("author") and not m.get("vote"): pg.click(f"#zb .side >> nth={random.randrange(2)}"); shot(pg, "phone-zingers-vote")
                    if g["stage"] == "vote" and m.get("author"): shot(pg, "phone-zingers-author")
                    if g["stage"] == "finalvote" and m.get("vote") is None:
                        choices = [i for i in range(len(g["cards"])) if i != m.get("own")]
                        if choices: pg.click(f"#zb .defn >> nth={random.choice(choices)}"); shot(pg, "phone-zingers-finalvote")
                    if g["stage"] in ("result", "scores"): shot(pg, "phone-zingers-" + g["stage"])
                if G == "fictionary" and g.get("me"):
                    m = g["me"]
                    if g["stage"] == "write" and not m.get("fake"):
                        pg.fill("#fake", random.choice(["A small brass bell hung from the collar of a cart horse", "an old word for a quarrel between neighbors", "To mumble while pretending to read aloud", "A stew of barley and turnips"]) + " " + name.lower())
                        shot(pg, "phone-fictionary-write"); pg.click("#fb .btn.go")
                    if g["stage"] == "vote" and m.get("vote") is None and not m.get("knew"):
                        n = len(g["cards"]); choices = [i for i in range(n) if i != m.get("own")]
                        pg.click(f"#fb .defn >> nth={random.choice(choices)}"); shot(pg, "phone-fictionary-vote")
                    if g["stage"] in ("reveal", "scores"): shot(pg, f"phone-fictionary-{g['stage']}")
            except Exception as e:
                # A tap that missed because the game moved on in the meantime is a race in this test, not a bug.
                now = (S(pg) or {}).get("g") or {}
                if now.get("stage") != g.get("stage") or now.get("round") != g.get("round") or now.get("night") != g.get("night"): continue
                errors.append(f"{name} ({G} {g.get('stage')}): {' | '.join(str(e).splitlines()[:4])}")
        time.sleep(.2)
    time.sleep(1.5); shot(tv, "tv-over"); shot(k, "host-over"); shot(ph[NAMES[-1]], "phone-over")
    res = get("/state")["result"]
    print(f"{G} with {len(NAMES)}: winners {res['winners']} in {int(time.time() - start)}s")
    if late: print("late joiner seated:", "p" + str(len(NAMES) + 1) in get("/state")["seats"] or any(pl["name"] == "Late" for pl in get("/state")["players"]))
    try: heard = get("/heard"); print("sounds:", sorted({e["sound"] for e in heard if "sound" in e}))
    except Exception: pass
    print("errors", errors)
    sys.exit(1 if errors else 0)
