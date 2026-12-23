#!/usr/bin/env python3
"""The demo sessions of the launch film: made-up programs in real terminals, for examples/film.rt. No agent, no model, no network.

sessions.py plan [OVER]  the sessions, one to a line, with tabs: name, folder, minutes since they are as they are, branch, state,
                       minutes since the person left (0: never there)
sessions.py plan logs  the same and one more: `logs` or `loom`, which write 100 MB at once, or the whole screen anew all the time
sessions.py crowd      forty others, for the part where the app is driven as fast as our tests do it
sessions.py run NAME   one of them. The file $FILM_CLOCK has the film's time in seconds. It tells the terminal its state (OSC 7501),
                       and a question is open until somebody types a digit.

The first character of a line says what it is: > the person, $ a tool, . the program, = a result, + and - a change.
"""
import base64, datetime, json, math, os, random, select, subprocess, sys, termios, textwrap, time, tty

# `ask` is when it asks, on the film's clock, and what. `gone` is for the one that the person left so many minutes ago; `did` is what it has done since.
ALL = [
    {"name": "checkout", "repo": "shop", "branch": "coupons", "minutes": 3, "bars": "2456675",
     "ask": (4.8, "permission", "Drop the old coupons table?", ["Yes", "Yes, but keep a backup", "No"]),
     "old": [">Move the coupons to a table of their own", "", "$read   db/schema.sql", "=412 lines", "$read   cart/total.go", "=190 lines", ".A cart holds the code of its coupon as text. It should point to a row, so that a coupon can change without touching old carts.", "",
             "$edit   db/0042_coupons.sql", "=18 added, 3 removed", "-coupon_code  text,", "+coupon_id    bigint references coupons (id),"],
     "live": ["$run    make test", "=214 passed", "", ".All tests pass, and nothing reads the old table any more."], "speed": 24,
     "after": [".Dropped. I run the tests once more without it.", "", "$run    make test", "=214 passed", "$edit   db/README.md", "=6 added, 9 removed", "", ".Coupons have a table of their own now, and carts point to it."]},
    {"name": "search", "repo": "shop", "branch": "typos", "minutes": 8, "bars": "4365745", "speed": 16,
     "ask": (15.6, "question", "Search the old orders too?", ["Yes, all of them", "Only those of this year"]),
     "old": [">A search with a typo should still find the product", "", "$run    go test ./search", "=2 failed", "$read   search/score.go", "=268 lines", ".Only the first word of a search gets a second chance. The others have to be spelled right.", ""],
     "live": ["$edit   search/score.go", "=31 added, 12 removed", "+for _, word := range words {", "+    best = max(best, near(word, name))", "+}",
              "$run    go test ./search", "=ok  2.8 s", "", ".Every word gets a second chance now."],
     "after": [".All of them, then.", "", "$edit   search/index.go", "=9 added, 2 removed"]},
    {"name": "uploads", "repo": "shop", "branch": "big-files", "minutes": 5, "bars": "3546576", "speed": 13,
     "ask": (14.4, "question", "Keep the original pictures too?", ["Keep both", "Only the small ones"]),
     "old": [">Pictures over 10 MB fail to upload", "", "$read   upload/handler.go", "=154 lines", "$run    make e2e", "=1 failed", ".The handler is fine. It is the proxy in front of it that cuts off whatever is larger than 10 MB.", ""],
     "live": ["$edit   deploy/proxy.conf", "=2 added, 2 removed", "-client_max_body_size  10m;", "+client_max_body_size  64m;", "$run    make e2e", "=12 passed"],
     "after": [".Both, then.", "", "$run    make e2e", "=14 passed"]},
    {"name": "sync", "repo": "notes", "branch": "resume", "minutes": 1, "bars": "5647657", "speed": 34,
     "old": [">Resume a sync that was cut off, instead of starting over", "", "$read   sync/queue.rs", "=530 lines", ".The offset is saved after the notes are sent, so a crash in between sends them twice."],
     "live": ["$edit   sync/queue.rs", "=24 added, 9 removed", "-self.offset.store(end);", "+transaction.put(OFFSET, end)?;", "+transaction.commit()?;", "",
              "$run    cargo test sync", "=38 passed", "", ".It picks up where it was. Next is how long it waits between two tries.", "", "$run    cargo bench resume", "=0.4 s for 9,000 notes", "$read   sync/retry.rs", "=121 lines",
              ".The wait doubles for ever. After an hour without a network it is longer than a day. A minute is enough.", "", "$edit   sync/retry.rs", "=5 added, 2 removed", "-wait *= 2;", "+wait = (wait * 2).min(A_MINUTE);", "$run    cargo test sync", "=40 passed", "",
              "$read   sync/clock.rs", "=77 lines", "$read   sync/merge.rs", "=265 lines", ".Two notes that were changed at the same time come in any order. Their names tell them apart.", "", "$edit   sync/merge.rs", "=11 added, 4 removed",
              "-a.changed.cmp(&b.changed)", "+a.changed.cmp(&b.changed).then(a.name.cmp(&b.name))", "$run    cargo test sync", "=43 passed", "", ".Now the page about it, for whoever comes after us.", "", "$edit   docs/sync.md", "=14 added, 2 removed", "$run    make docs", "=ok", "",
              "$run    cargo clippy", "=2 warnings", "$edit   sync/queue.rs", "=2 added, 2 removed", "$run    cargo test", "=317 passed", "", ".Everything passes. I look through the change once more.", "", "$read   sync/queue.rs", "=545 lines", "$read   sync/retry.rs", "=124 lines"]},
    {"name": "offline", "repo": "notes", "branch": "cache", "minutes": 12, "bars": "2354465", "speed": 14,
     "ask": (15.0, "question", "Which notes should stay offline?", ["The last hundred", "All of them"]),
     "old": [">Open the notes without a network", "", "$read   store/cache.rs", "=347 lines", "$read   store/open.rs", "=96 lines", ".Opening waits for the server, even for a note that is already here. It needn't.", ""],
     "live": ["$edit   store/cache.rs", "=44 added, 17 removed", "-let note = server.fetch(id).await?;", "+let note = cache.get(id).or(server.fetch(id)).await?;", "$run    cargo test store", "=61 passed"],
     "after": [".The last hundred, then.", "", "$edit   store/cache.rs", "=8 added, 1 removed"]},
    {"name": "export", "repo": "notes", "branch": "pdf", "minutes": 6, "bars": "2365647", "speed": 11, "gone": 64,
     "said": "Long notes lose their last page. Fix that first.",
     "did": [(52, "edit", "pdf/layout.rs", 6, 1), (31, "run", "cargo test pdf", "Test the pages"), (9, "edit", "pdf/footer.rs", 12, 4)],
     "old": [">Long notes lose their last page. Fix that first.", "", "$run    cargo test pdf", "=1 failed", "$read   pdf/layout.rs", "=402 lines",
             ".The footer is measured after the page is cut, so the last lines have no room.", "", "$edit   pdf/layout.rs", "=6 added, 1 removed", "-let room = page.high;", "+let room = page.high - foot;", "$run    cargo test pdf", "=27 passed", "",
             ".The last page is back. A footer with two lines is next.", "", "$read   pdf/fonts.rs", "=130 lines", "$run    cargo test footer", "=1 failed", ".Both lines are drawn, but only one is counted.", ""],
     "live": ["$edit   pdf/footer.rs", "=12 added, 4 removed", "-foot.high = LINE;", "+foot.high = LINE * lines;", "$run    cargo test pdf", "=28 passed", "", ".Both kinds of footer fit."], "from": 1.0,
     # What it has said at the end, if it is the one that is OVER; the app reads it from the record.
     "answer": "The last page is back. The footer was measured after the page was cut, so now I measure it first. All 28 tests pass."},
    {"name": "icons", "repo": "notes", "branch": "redraw", "minutes": 3100, "bars": "", "old": [".Done."], "rests": True},
    {"name": "backup", "repo": "notes", "branch": "nightly", "minutes": 4500, "bars": "", "old": [".Done."], "rests": True},
    {"name": "login", "repo": "notes", "branch": "passkeys", "minutes": 5900, "bars": "", "old": [".Done."], "rests": True},
]

# Those of the act about speed. They take their time from the Mac's own clock, or, while pictures are taken, from the file $FILM_CLOCK.full.
FULL = [{"name": "logs", "repo": "shop", "branch": "main", "minutes": 1, "bars": "2456675"}, {"name": "loom", "repo": "shop", "branch": "main", "minutes": 1, "bars": "4365745"}]

# Forty, in four repositories. Each has a long past, and then waits.
CROWD = [(repo, name) for repo, names in (
    ("notes", "sync export search tags offline share themes import history widgets"), ("shop", "checkout uploads coupons refunds stock emails taxes reviews invoices wishlist"),
    ("maps", "tiles routes labels traffic places zoom compass layers offsets terrain"), ("radio", "player queue lyrics volume sleep charts albums podcasts stations mixer")) for name in names.split()]


def past(name):
    """10,000 lines as a long build leaves them, always the same for a name, which is in each of them."""
    rng = random.Random(name)
    parts = "parser store cache index router view model queue theme clock merge retry".split()
    for n in range(1, 10001):
        part, ms = rng.choice(parts), rng.randint(1, 900)
        if n % 23 == 0: yield f"\x1b[31m  - {name} {n:05} {part}.rs is {ms} lines long\x1b[m"
        elif n % 23 == 1: yield f"\x1b[32m  + {name} {n:05} {part}.rs is two files now\x1b[m"
        else: yield f"\x1b[90m{name} {n:05} \x1b[m test {part}::{rng.choice(parts)}_{rng.choice(('is_kept', 'comes_back', 'has_an_end', 'can_be_empty'))} \x1b[90mok {ms} ms\x1b[m"


def full(it):
    before = termios.tcgetattr(0)
    tty.setcbreak(0)
    record(it)
    try: {"logs": pour, "loom": weave}[it["name"]]()
    finally: termios.tcsetattr(0, termios.TCSADRAIN, before)


def crowd(name):
    before = termios.tcgetattr(0)
    tty.setcbreak(0)
    try:
        sys.stdout.write("\r\n".join(past(name)) + "\x1b]7501;state=working\x07")
        sys.stdout.flush()
        while os.read(0, 64): pass
    finally: termios.tcsetattr(0, termios.TCSADRAIN, before)


LINE, LINES = 64, 1_562_500


def pour():
    """100,000,000 bytes of numbered lines at once, plain ones as in tools/measure.sh, whenever Enter is pressed; `c` clears the screen for another time. What the file
    $FILM_CLOCK.full holds is `all`, or, while pictures are taken, the number of the line that has to be at the top: it writes up to there and waits."""
    rng, some = random.Random(7), []
    parts = "parser store cache index router view model queue theme clock merge retry".split()
    for _ in range(997):
        text = f"test {rng.choice(parts)}::{rng.choice(parts)}_{rng.choice(('is_kept', 'comes_back', 'has_an_end', 'can_be_empty'))}"
        some.append(f"  {text:<51}ok\r\n")
    whole = "".join(f"{n:07}{some[n % 997]}" for n in range(1, LINES + 1)).encode()
    assert len(whole) == LINE * LINES == 100_000_000, len(whole)
    first = b"\x1b[2J\x1b[3J\x1b[999;1H$ cat build.log"
    def write(some):
        some = memoryview(some)
        while some: some = some[os.write(1, some[:65536]):]
    write(first + b"\x1b]7501;state=working\x07")
    while key := os.read(0, 1):
        if key == b"c": write(first); continue
        write(b"\r\n")
        done = 0
        while done < LINES:
            try:
                with open(os.environ["FILM_CLOCK"] + ".full") as file: until = file.read()
            except OSError: until = ""
            until = LINES if until == "all" else min(LINES, int(until) + os.get_terminal_size().lines - 2) if until.isdigit() and until != "0" else 0
            if until > done: write(whole[done * LINE:until * LINE]); done = until
            else: time.sleep(.004)
        write(b"\x1b[m$ ")


def weave():
    """The whole screen written anew 60 times a second, every row of it addressed and every cell coloured, as a full-screen program does: threads that go
    over and under each other, along which the light moves. The picture for a time is always the same, and comes again after 4.8 s."""
    wide = high = 0
    def grey(x, y, at):
        across, turn = (x // 2 + y) % 2, 2 * math.pi
        k = math.sin(turn * (x / wide * (1 + y % 3) - at * (1 + y % 2) + y * .37)) if across else math.sin(turn * (y / high * (1 + x // 2 % 3) + at * (1 + x // 2 % 2) + x // 2 * .61))
        return across, 236 + round((k + 1) / 2 * (17 if across else 9))
    def picture(at):
        rows = []
        for y in range(high):
            row = [f"\x1b[{y + 1};1H"]
            for x in range(wide):
                across, light = grey(x, y, at)
                row.append(f"\x1b[38;5;{light}m{'━' if across else '┃'}")
            rows.append("".join(row))
        return ("\x1b[?2026h\x1b[?25l" + "".join(rows) + "\x1b[?2026l").encode()
    sys.stdout.write("\x1b]7501;state=working\x07"); sys.stdout.flush()
    last = None
    while True:
        if (wide, high) != tuple(os.get_terminal_size()):
            wide, high = os.get_terminal_size()
            sys.stdout.write("\x1b[2J"); sys.stdout.flush()
            all, last = [picture(n / 288) for n in range(288)], None
        try:
            with open(os.environ["FILM_CLOCK"] + ".full") as file: said = file.read()
        except OSError: said = ""
        n = int(time.monotonic() * 60) if said == "all" else int(said) if said.isdigit() else last
        if n is None or n == last: time.sleep(.001); continue
        some = memoryview(all[n % 288])
        while some: some = some[os.write(1, some):]
        last = n


DIM, BOLD, GREEN, RED, PLAIN = "90", "1", "32", "31", ""


def said(it, now):
    """What the person said last, and what was done since, as the app reads them for somebody who comes back."""
    if "said" not in it: return []
    rows = []
    def row(back, kind, **more):
        at = datetime.datetime.fromtimestamp(now - back * 60, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        rows.append(json.dumps({"parentUuid": None, "isSidechain": False, "type": kind, "timestamp": at, **more}, separators=(",", ":")))
    row(it["gone"], "user", message={"content": it["said"]}, origin={"kind": "human"}, promptSource="typed")
    for n, (back, what, name, *lines) in enumerate(it["did"]):
        given = {"file_path": os.getcwd() + "/" + name} if what == "edit" else {"command": name, "description": lines[0]}
        result = {"structuredPatch": [{"lines": ["+"] * lines[0] + ["-"] * lines[1]}]} if what == "edit" else {"stdout": ""}
        row(back, "assistant", message={"id": f"d{n}", "content": [{"type": "tool_use", "id": f"t{n}", "name": "Edit" if what == "edit" else "Bash", "input": given}]})
        row(back, "user", message={"content": [{"type": "tool_result", "tool_use_id": f"t{n}", "content": "", "is_error": False}]}, toolUseResult=result)
    if over(it): row(8, "assistant", message={"id": "answer", "content": [{"type": "text", "text": it["answer"]}]})
    return rows


def over(it): return it["name"] == os.environ.get("FILM_OVER")


def work(at, name, tokens):
    return json.dumps({"parentUuid": None, "isSidechain": False, "type": "assistant", "timestamp": at, "message": {
        "id": name, "content": [{"type": "text", "text": "."}], "usage": {"output_tokens": tokens}}}, separators=(",", ":"))


def goes_on(it, n):
    """A take lasts minutes on the Mac's own clock, which the bars go by. So the work goes on meanwhile, a sixth of a bar at a time."""
    at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    with open(f"{os.environ['TARAE_HOME']}/{it['name']}.jsonl", "a") as file: file.write(work(at, f"n{n}", int(it["bars"][n // 6 % len(it["bars"])]) * 17) + "\n")


def record(it):
    """What the bars in the list are drawn from: how much was done in each of the last minutes."""
    path = f"{os.environ['TARAE_HOME']}/{it['name']}.jsonl"
    now, rows = time.time(), []
    for back, digit in reversed(list(enumerate(reversed(it["bars"]), 1))):
        at = datetime.datetime.fromtimestamp(now - back * 120, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        rows.append(work(at, f"m{back}", int(digit) * 100))
    rows += said(it, now + int(os.environ.get("FILM_AHEAD") or 0))
    with open(path, "w") as file: file.writelines(line + "\n" for line in rows)
    given = json.dumps({"session_id": it["name"], "transcript_path": path, "source": "startup"}).encode()
    subprocess.run([os.environ["FILM_CLI"], "hook", "start"], input=given, stdout=subprocess.DEVNULL)
    if over(it):
        given = json.dumps({"session_id": it["name"], "transcript_path": path, "last_assistant_message": it["answer"], "stop_hook_active": True}).encode()
        subprocess.run([os.environ["FILM_CLI"], "hook", "stop"], input=given, stdout=subprocess.DEVNULL)


def typed(lines, letters):
    """So many letters of the lines. A line's end takes as long as a few."""
    out = []
    for line in lines:
        if letters <= 0: break
        out.append(line[:1] + line[1:][:math.ceil(letters)])
        letters -= len(line) + 6
    return out


class Session:
    def __init__(self, it): self.it, self.answered = it, None

    def waits(self, t): return "ask" in self.it and t >= self.it["ask"][0] and self.answered is None

    def lines(self, t):
        it, ask = self.it, self.it.get("ask")
        if over(it): return it["old"] + it["live"][:-1] + ["." + it["answer"]]
        until = min(t, ask[0]) if ask else t
        out = it["old"] + typed(it.get("live", []), (until + 1.5 - it.get("from", 0)) * it.get("speed", 12))
        if self.waits(t):
            out += ["", "?" + ask[2]] + [("*" if n == 0 else " ") + f"{n + 1}  {one}" for n, one in enumerate(ask[3])]
        elif self.answered is not None:
            out += [""] + typed(it.get("after", []), (t - self.answered) * 42)
        return out

    def state(self, t):
        if self.it.get("rests"): return "idle"
        if over(self.it): return "done"
        if not self.waits(t): return "working"
        _, kind, text, _ = self.it["ask"]
        return f"blocked:kind={kind}:msg=" + base64.b64encode(text.encode()).decode()


def styled(line, wide):
    kind, rest = line[:1], line[1:]
    pieces = {">": [("you     ", DIM), (rest, BOLD)], "&": [("        ", DIM), (rest, BOLD)], "$": [(rest[:7].ljust(8), DIM), (rest[7:], PLAIN)], ".": [(rest, PLAIN)], "=": [("        " + rest, DIM)],
              "+": [("        + " + rest, GREEN)], "-": [("        - " + rest, RED)], "?": [(rest, BOLD)],
              "*": [(" " + rest + " ", "7")], " ": [(" " + rest, PLAIN)]}.get(kind, [])
    out = ""
    for text, look in pieces:
        text = text[:max(0, wide)]
        wide -= len(text)
        out += f"\x1b[{look}m{text}\x1b[m"
    return out


def folded(line, wide):
    """What is said goes on in the next row, between words. The rest is short enough."""
    if line[:1] == ".": return ["." + it for it in textwrap.wrap(line[1:], min(wide - 1, 62))] or [line]
    if line[:1] == ">": return [("&" if n else ">") + it for n, it in enumerate(textwrap.wrap(line[1:], min(wide - 9, 54)))]
    return [line]


def drawn(lines):
    wide, high = os.get_terminal_size()
    room = max(1, high - 2)
    lines = [it for line in lines for it in folded(line, wide)][-room:]
    rows = [styled(it, wide) for it in lines] + ["", f"\x1b[{DIM}m>\x1b[m"]
    return "\x1b[?2026h\x1b[H" + "\r\n".join(it + "\x1b[K" for it in rows) + f"\x1b[J\x1b[{len(rows)};3H\x1b[?2026l"


LAST = [0.0]


def clock():
    """While the file is written it is empty, and then the time is what it was."""
    try:
        with open(os.environ["FILM_CLOCK"]) as file: LAST[0] = float(file.read())
    except (OSError, ValueError): pass
    return LAST[0]


def run(name):
    before = termios.tcgetattr(0)
    tty.setcbreak(0)
    it = next(it for it in ALL if it["name"] == name)
    if os.environ.get("FILM_CALM"): it.pop("ask", None)
    session, told, shown = Session(it), None, None
    record(it)
    began, n = time.time(), 0
    try:
        while True:
            if it["bars"] and time.time() > began + n * 20: goes_on(it, n); n += 1
            t = clock()
            state, picture = session.state(t), drawn(session.lines(t))
            if picture != shown: sys.stdout.write(picture)
            if state != told: sys.stdout.write(f"\x1b]7501;state={state}\x07")
            sys.stdout.flush()
            shown, told = picture, state
            if select.select([0], [], [], .008)[0]:
                key = os.read(0, 64)
                if not key: return
                if key[:1].isdigit() and session.waits(clock()): session.answered = clock()
    finally: termios.tcsetattr(0, termios.TCSADRAIN, before)


if __name__ == "__main__":
    if sys.argv[1:2] == ["plan"]:
        for it in ALL + [it for it in FULL if it["name"] in sys.argv[2:]]: print(it["name"], it["repo"], 8 if it["name"] in sys.argv[2:] and it in ALL else it["minutes"], it["branch"], "idle" if it.get("rests") else "done" if it["name"] in sys.argv[2:] and it in ALL else "working", it.get("gone", it["minutes"] if it.get("rests") else 0), sep="\t")
    elif sys.argv[1:2] == ["crowd"]:
        for n, (repo, name) in enumerate(CROWD): print(name, repo, 1 + n * 7 % 50, "main" if n % 10 == 0 else f"{name}-{n % 7 + 2}", "working", 0, sep="\t")
    elif sys.argv[2] in [name for _, name in CROWD] and os.environ.get("FILM_CROWD"): crowd(sys.argv[2])
    elif sys.argv[2] in [it["name"] for it in FULL]: full(next(it for it in FULL if it["name"] == sys.argv[2]))
    else: run(sys.argv[2])
