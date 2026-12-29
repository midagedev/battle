#!/usr/bin/env python3
"""The sessions of docs/film/first.html as programs in real terminals, for examples/scene.rt. No agent, no model, no network.

scene.py plan [rows|back|crowd|LANG]...  what there is and when it changes, one to a line, with tabs
scene.py run NAME VARIANT...          the program of one session: it is as the film has it at the time that the file $SCENE_CLOCK
                                      says, and tells the terminal its state (OSC 7501)

The clock has a time of the film, "12", or "play 0 START" with the time at which it began: then it runs, and a question is open
until somebody types a digit. The lines are those of the film; change them there first.
"""
import base64, datetime, json, math, os, re, select, signal, subprocess, sys, termios, time, tty, unicodedata

# The first character of a line says what it is: > the person, o a tool, . the agent, "," more of it, ~ a result, + and - a change.
FILM = [
    {"name": "checkout flow",
     "repo": "shop",
     "bars": "2456675",
     "ask": [8.6,12.2,"permission","Drop the legacy coupon column?",["Yes","Yes, and keep a backup","No"],0],
     "old": [">Where are coupons read?","","oGrep(coupon_code)","~  9 files","oRead(cart/total.go)","~  188 lines",".Three places read the text column. The rest go",",through the cart, which is already typed.","oUpdate(cart/total.go)","~  12 added, 21 removed","-  if c.Code != \"\" {","+  if c.Coupon != nil {","oBash(go build ./...)","~  ok",".Nothing reads the old column now.",""],
     "said": [">Move coupons to the new table","","oRead(db/schema.sql)","~  412 lines","oUpdate(db/migrate/0042.sql)","~  18 added, 3 removed","-  coupon_code  text,","+  coupon_id    bigint references coupons,","",".The old column has no readers left."],
     "after": [".Dropping it, then running the suite.","oBash(make test)","~  214 passed",".Coupons are on the new table. All green."]},
    {"name": "search ranking",
     "repo": "shop",
     "bars": "4365745",
     "old": ["oGrep(func near)","~  2 files"],
     "said": [">Typos should still find the product","","oRead(search/score.go)","~  268 lines",".Only the first word gets a second chance."],
     "live": ["oUpdate(search/score.go)","~  31 added, 12 removed","+  for _, w := range words {","+      best = max(best, near(w, q))","+  }","oBash(go test ./search/...)","~  ok  2.8s"]},
    {"name": "image uploads",
     "repo": "shop",
     "bars": "3546576",
     "ask": [0.7,3.2,"question","Keep the originals too?",["Keep both","Only the resized"],1],
     "old": ["oBash(curl -F f=@big.jpg /upload)","~  413 Too Large",".It never reaches our code.",""],
     "said": [">Uploads over 10 MB fail","","oRead(upload/handler.go)",".The limit is in the proxy, not here.","oUpdate(deploy/nginx.conf)","~  2 added, 2 removed"],
     "after": [".Only the resized ones, then.","oBash(make e2e)","~  12 passed"]},
    {"name": "sync resume",
     "repo": "notes",
     "bars": "5647657",
     "old": ["oGrep(offset)","~  6 files"],
     "said": [">Resume a sync that was cut off","","oRead(sync/queue.rs)","~  530 lines",".The offset is saved after the batch, so a",",crash sends it twice. Saving both at once."],
     "live": ["oUpdate(sync/queue.rs)","~  24 added, 9 removed","-  self.offset.store(end);","+  tx.put(OFFSET, end)?;","+  tx.commit()?;","","oBash(cargo test sync)","~  38 passed",".A cut-off sync now picks up where it was.","oBash(cargo bench resume)","~  1.9 ms, was 41 ms"]},
    {"name": "offline mode",
     "repo": "notes",
     "bars": "2354465",
     "old": ["oBash(cargo test store)","~  58 passed","oGrep(await fetch)","~  3 files",""],
     "said": [">Notes should open without a network","","oRead(store/cache.rs)",".Opening waits for the server. It needn't."],
     "live": ["oUpdate(store/cache.rs)","~  44 added, 17 removed","oBash(cargo test store)","~  61 passed"]},
    {"name": "rate limiter",
     "repo": "api",
     "bars": "4657564",
     "ask": [2.9,5.4,"permission","Run load test against staging?",["Yes","No"],0],
     "old": [">Why do some clients see 429 at night?","","oBash(battle read ingest)","~  200 lines","oGrep(TooManyRequests)","~  4 files",".The nightly import uses up the shared bucket by",",00:03, and everyone else waits for the refill.","oRead(gate/bucket.go)","~  96 lines","oWrite(gate/bucket_test.go)","~  58 lines","+  busy := client(\"import\", 900)","+  calm := client(\"web\", 5)","oBash(go test ./gate)","~  1 failed, as it should",""],
     "said": [">One client can starve the others","","oRead(gate/limit.go)",".One bucket for all. Giving each key its own.","oUpdate(gate/limit.go)","~  52 added, 20 removed"],
     "after": [".Running it.","oBash(k6 run burst.js)","~  p99 84 ms, no client starved"]},
    {"name": "release notes",
     "repo": "api",
     "bars": "3443210",
     "done": 10.4,
     "old": [],
     "said": [">Write up what changed in 2.4","","oBash(git log --oneline v2.3..)","~  47 commits","oWrite(docs/2.4.md)","~  62 lines","",".The five things people will notice come first."]},
    {"name": "flaky login test",
     "repo": "api",
     "bars": "2365647",
     "old": [],
     "said": [">It fails one run in twenty","","oBash(go test -run Login -count 200)","~  9 failed",".All nine fail within 2 ms of midnight UTC."],
     "live": ["oUpdate(auth/login_test.go)","~  6 added, 1 removed","oBash(go test -run Login -count 2000)","~  2000 passed"]},
]
BRANCHES = ["coupons", "typos", "big-files", "resume", "cache", "per-key", "main", "login"]
MINUTES = [3, 8, 2, 0, 12, 5, 1, 6]
RESTING = [("size chart", "shop"), ("gift cards", "shop"), ("tax rounding", "shop"), ("export to PDF", "notes"), ("dark icons", "notes"),
           ("tag colors", "notes"), ("pagination", "api"), ("key rotation", "api"), ("health check", "api")]
WEEK = 7 * 24 * 60
SELECT = [(0, 3), (2.4, 2), (4.6, 5), (11.2, 0)]
KEYS = [(2.4, "j"), (3.2, "2"), (4.6, "j"), (5.4, "1"), (11.2, "j"), (12.2, "1")]


def made_up(words):
    """What is said in the language of the picture, by its English: examples/scene/LANG.txt."""
    for word in words:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene", word + ".txt")
        if not os.path.exists(path): continue
        with open(path, encoding="utf-8") as file: return dict(re.findall(rf"^en: (.+)\n{re.escape(word)}: (.+)$", file.read(), re.M))
    return {}


def cells(text): return sum(2 if unicodedata.east_asian_width(it) in "WF" else 1 for it in text)


HAN = re.compile("[\u2e80-\ua4cf\uff00-\uffef]")


def broken(text, wide):
    """Between words, and in Japanese and Chinese between any two letters, but none begins with what belongs to the one before it."""
    rows = [""]
    for it in re.findall(r"\s+|[\u2e80-\ua4cf][\u3001\u3002\uff01-\uff1f\u300d\uff09\u30fc\u3005ぁぃぅぇぉっゃゅょァィゥェォッャュョ]*|[^\s\u2e80-\ua4cf]+", text):
        if rows[-1] and cells(rows[-1] + it.rstrip()) > wide: rows.append("")
        rows[-1] += it if rows[-1] or it.strip() else ""
    return [it.rstrip() for it in rows]


def narrowed(lines, wide):
    """What people and agents say, as an agent breaks it in a terminal that is narrower than the film's."""
    out, lines = [], list(lines)
    while lines:
        kind, text = lines[0][:1], lines.pop(0)[1:]
        if not kind or kind not in ">.!": out.append(kind + text); continue
        more = []
        while kind == "." and lines and lines[0][:1] == ",": more.append(lines.pop(0))
        if all(cells(it) <= wide - 2 for it in [text] + [it[1:] for it in more]): out += [kind + text] + more; continue
        for it in more: text += ("" if HAN.match(text[-1:]) or HAN.match(it[1:]) else " ") + it[1:]
        first, *rest = broken(text, wide - (0 if kind == "!" else 2))
        out += [kind + first] + [{".": ",", ">": "!  ", "!": "!"}[kind] + it for it in rest]
    return out


def said(lines, book):
    """What the agent says in more than one line is one text, and is broken anew."""
    out, lines = [], list(lines)
    while lines:
        kind, text = lines[0][:1], lines.pop(0)[1:]
        more = []
        while kind == "." and lines and lines[0][:1] == ",": more.append(lines.pop(0))
        whole = " ".join([text] + [it[1:] for it in more])
        if whole not in book: out += [kind + text] + more; continue
        rows = broken(book[whole], 48 if kind == "." else 999)
        out += [kind + rows[0]] + ["," + it for it in rows[1:]]
    return out


def film(words):
    """The sessions, what is chosen and the keys, as the film has them with `?back` and `?crowd`, or as
    `rows.html` has them. With a language, such as `ko`, the people and the agents write in it."""
    out = moments(words)
    book = made_up(words)
    if book:
        for it in FILM:
            ask = it.get("ask")
            if ask: it["ask"] = ask[:3] + [book.get(ask[3], ask[3]), [book.get(one, one) for one in ask[4]], ask[5]]
            for part in ("old", "said", "live", "after"):
                if part in it: it[part] = said(it[part], book)
            it["name"] = book.get(it["name"], it["name"])
        RESTING[:] = [(book.get(name, name), repo) for name, repo in RESTING]
    return out


def moments(words):
    if "rows" in words:
        for at, times in ((0, (4.2, 7.2)), (2, (1, 8.6)), (5, (2.6, 5.6))): FILM[at]["ask"][:2] = times
        del FILM[6]["done"]
        return [(0, 3)], []
    if "crowd" in words:
        asks = {1: "Rank by stock as well?", 4: "Keep for 30 days?"}
        for at, since in ((0, 3.2), (1, 1.2), (2, 5.2), (4, .4), (5, 2.2)):
            old = FILM[at].get("ask") or [0, 0, "question", asks.get(at), ["Yes", "No"], 0]
            FILM[at]["ask"] = [since, 99] + old[2:5] + [0]
        # One of those that wait has been gone to, and the next one calls.
        return [(0, 3)] + ([(6, 5)] if "back" in words else []), []
    if "back" in words:
        FILM[5]["ask"][:2] = [-9, 7]
        for at in (0, 2): del FILM[at]["ask"]
        return [(0, 3), (1.8, 5)], [(1.8, "j"), (7, "1")]
    return SELECT, KEYS


def plan(words):
    chosen, keys = film(words)
    say = lambda *it: print(*it, sep="\t")
    for it, ago, branch in zip(FILM, MINUTES, BRANCHES):
        asks = "ask" in it and it["ask"][0] < 0
        say("session", it["name"], it["repo"], 7 if asks else ago, 38 if asks else 0, "blocked" if asks else "working", branch,
            "personal" if "rows" in words and it["repo"] == "notes" else "work")
    for name, repo in RESTING: say("session", name, repo, WEEK + 60, WEEK + 60, "idle", "main", "work")
    changes = {t for it in FILM for t in it.get("ask", [])[:2] + [it.get("done", 0)] if 0 < t < 99}
    for t in sorted(changes): say("change", t)
    for t, at in chosen: say("select", t, FILM[at]["name"])
    for t, key in keys: say("key", t, key)


def record(it):
    """A record of the conversation as Claude Code keeps one, for the bars and for what is said on coming back."""
    id = it["name"].replace(" ", "-")
    path = f"{os.environ['TARAE_HOME']}/{id}.jsonl"
    now = time.time()
    out = []
    def row(kind, ago, **more):
        at = datetime.datetime.fromtimestamp(now - ago * 60, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        out.append((-ago, json.dumps({"parentUuid": None, "isSidechain": False, "type": kind, "timestamp": at, **more}, separators=(",", ":"))))
    def did(ago, id, name, given, result):
        row("assistant", ago, message={"id": id, "content": [{"type": "tool_use", "id": id, "name": name, "input": given}]})
        row("user", ago, message={"content": [{"type": "tool_result", "tool_use_id": id, "content": "", "is_error": False}]}, toolUseResult=result)
    if it is FILM[5]:
        row("user", 38, message={"content": it["said"][0][1:]}, origin={"kind": "human"}, promptSource="typed")
        did(31, "t1", "Edit", {"file_path": "gate/limit.go"}, {"structuredPatch": [{"lines": ["+x"] * 52 + ["-x"] * 20}]})
        did(12, "t2", "Bash", {"command": "go test ./gate"}, {"stdout": "24 passed"})
    for back, digit in enumerate(reversed(it["bars"]), 1):
        row("assistant", back * 2, message={"id": f"m{back}", "content": [{"type": "text", "text": "."}], "usage": {"output_tokens": int(digit) * 100}})
    with open(path, "w") as file: file.writelines(line + "\n" for _, line in sorted(out, key=lambda one: one[0]))
    given = json.dumps({"session_id": id, "transcript_path": path, "source": "startup"}).encode()
    subprocess.run([os.environ["SCENE_CLI"], "hook", "start"], input=given, stdout=subprocess.DEVNULL)


def typed(out, lines, since, speed, t):
    left = (t - since) * speed
    for line in lines:
        if left <= 0: return
        size = max(6, len(line))
        out.append(line[0:1] + line[1:][:math.ceil(len(line[1:]) * min(1, left / size))])
        left -= size + 7


class Session:
    def __init__(self, it):
        self.it, self.name, self.ask = it, it["name"], it.get("ask")
        self.answered = None  # when, and with which

    def is_open(self, t, plays):
        if not self.ask or t < self.ask[0]: return False
        return self.answered is None if plays else t < self.ask[1]

    def lines(self, t, plays):
        it, ask = self.it, self.ask
        out = it.get("old", []) + it.get("said", [])
        waits = self.is_open(t, plays)
        if waits:
            chosen = 0 if plays or ask[1] - t >= .35 else ask[5]
            out += ["", "!" + ask[3]] + [("*" if n == chosen else " ") + f"{n + 1}. {one}" for n, one in enumerate(ask[4])]
        elif ask and t >= ask[0]:
            out.append("")
            typed(out, it.get("after", []), (self.answered if plays else ask[1]) + .1, 46, t)
        if not waits: typed(out, it.get("live", []), .2 + len(self.name) % 5 * .35, 17 if self.it is FILM[3] else 11, t)
        return out

    def state(self, t, plays):
        if self.is_open(t, plays): return f"blocked:kind={self.ask[2]}:msg=" + base64.b64encode(self.ask[3].encode()).decode()
        return "done" if t >= self.it.get("done", 99) else "working"


DIM, BOLD, GREEN, RED, BLUE, MID, CLAY = "90", "1", "32", "91", "1;94", "37", "38;5;173"


def styled(line, wide):
    """The line's pieces, cut where the terminal ends."""
    kind, rest = line[:1], line[1:]
    pieces = {
        ">": [("› ", BOLD + ";" + DIM), (rest, BOLD)], "o": [("● ", GREEN), (rest, BOLD)], ".": [("● ", CLAY), (rest, "")],
        ",": [("  " + rest, "")], "~": [("  └ " + rest.strip(), DIM)], "+": [("  + " + rest, GREEN)], "-": [("  - " + rest, RED)],
        "!": [(rest, BOLD)], "*": [("› " + rest, BLUE)], " ": [("  " + rest, MID)],
    }.get(kind, [])
    out = ""
    for text, look in pieces:
        text = text[:max(0, wide)]
        wide -= len(text)
        out += f"\x1b[{look}m{text}\x1b[m"
    return out


def drawn(lines):
    """All of the screen: the newest lines, a rule, and the line to type in with the cursor."""
    wide, high = os.get_terminal_size()
    room = max(1, high - 2)
    # In a low one a row stays free below the question, as in the high ones.
    lines = narrowed(lines, wide)[-(room - 1 if high < 18 else room):]
    rows = [styled(it, wide) for it in lines] + [""] * (room - len(lines)) + [f"\x1b[{DIM}m" + "─" * wide + "\x1b[m", f"\x1b[{DIM}m›\x1b[m"]
    return "\x1b[?2026h\x1b[H" + "\r\n".join(it + "\x1b[K" for it in rows) + f"\x1b[{high};3H\x1b[?2026l"


def clock():
    try:
        with open(os.environ["SCENE_CLOCK"]) as file: words = file.read().split()
        return (float(words[1]) + time.time() - float(words[2]), True) if words[0] == "play" else (float(words[0]), False)
    except (OSError, ValueError, IndexError):
        return 0.0, False


def run(name, words):
    film(words)
    signal.signal(signal.SIGWINCH, lambda *_: None)
    before = termios.tcgetattr(0)
    tty.setcbreak(0)
    told = shown = None
    def write(text):
        sys.stdout.write(text)
        sys.stdout.flush()
    try:
        found = next((it for it in FILM if it["name"] == name), None)
        session = Session(found) if found else None
        if found: record(found)
        while True:
            t, plays = clock()
            state = session.state(t, plays) if session else "idle"
            picture = drawn(session.lines(t, plays) if session else [">" + name[:1].upper() + name[1:], "", ".Done."])
            if picture != shown: write(picture)
            if state != told: write(f"\x1b]7501;state={state}\x07")
            shown, told = picture, state
            if select.select([0], [], [], .04 if session else .5)[0]:
                key = os.read(0, 64)
                if not key: return
                if session and key[:1].isdigit() and session.is_open(*clock()): session.answered = clock()[0]
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, before)


if __name__ == "__main__":
    if sys.argv[1:2] == ["plan"]: plan(sys.argv[2:])
    else: run(sys.argv[2], sys.argv[3:])
