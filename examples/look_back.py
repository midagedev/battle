"""Made-up days with coding agents, as Claude Code writes them down, for look_back.rt: python3 look_back.py HOME [KIND]

What is said is that of the film of 0.4.1 (docs/film/find/talks.txt), and so are its pictures (docs/film/find/pictures.py). KIND:
  week     seven days, with two or three times a day at which three or four sessions are at work (without one, this)
  day N    the same week, and on its last day N sessions
  long     the same week, and on its last day three of which one says a word and one says pages
  shots    the same week, and on its last day four sessions that only sent pictures, forty each
  gone     that, but the pictures aren't there any more
  pages    the same, with long words and no pictures
  first    only an hour of today
  month N  five such weeks, each session with N megabytes of what its tools gave
  empty    nothing yet
  real F   nothing of its own: the sessions of that list, of all accounts. Their records are only read
Prints the time of the clock that is "now", in milliseconds.
"""
import base64, json, os, pathlib, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone

home, kind, more = sys.argv[1], (sys.argv + ["week"])[2], (sys.argv + ["", "", ""])[3]
top = home + "/look"
os.makedirs(home + "/restore", exist_ok=True)
if kind == "real":
    rows = json.load(open(more))
    # Those that run stay so: one that only seemed to have ended would be left out, as its conversation is open elsewhere.
    for row in rows:
        if row["state"] != "running": row["ended"] = row.get("ended") or int(time.time() * 1000)
    json.dump(rows, open(home + "/restore/sessions.json", "w"))
    print(int(time.time() * 1000))
    sys.exit()

film = pathlib.Path(__file__).resolve().parent.parent / "docs/film/find"
# The film's letters aren't in the repository. Those of the system stand in for them.
letters = pathlib.Path(top) / "letters"; letters.mkdir(parents=True, exist_ok=True)
font = letters / "Anybody.ttf"
if not font.exists(): font.symlink_to("/System/Library/Fonts/SFNS.ttf")
subprocess.run([sys.executable, "-I", film / "pictures.py", letters, letters], check=True, stdout=sys.stderr)
picture = lambda name: {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": (letters / f"{name}.b64").read_text()}}

ME, IT = "me", "it"
talks = {}
for line in (film / "talks.txt").read_text().split("\n"):
    if line.startswith("#"):
        name, repo, branch, _ = [it.strip() for it in line[1:].split("|")]
        talks[name] = (repo, branch, [])
        said = talks[name][2]
    elif line[:1] in "<>" and line.strip(): said.append((ME if line[0] == ">" else IT, line[1:].strip()))
# What each session said when it came back to its work.
AGAIN = {
 "full text": [(ME, "It finds Berg but not Bergen"), (IT, "It looks for the beginning of a word now, not only for all of it."), (ME, "And with a typing mistake?"), (IT, "One wrong letter is allowed from five letters on.")],
 "gapless albums": [(ME, "Now there is a click between the songs"), (IT, "The two were joined a few samples too early. They meet at zero now."), (ME, "On headphones too?"), (IT, "Yes. I looked at both waves where they meet.")],
 "new addresses": [(ME, "How many still come by an old link?"), (IT, "Nine of a hundred, and all of them arrive."), (ME, "Where do they come from?"), (IT, "Most from two old posts. Their authors can change them."), (ME, "Write to both, I will send it"), (IT, "Two short letters are in the drafts folder.")],
 "slow start": [(ME, "On the old phone it is still slow"), (IT, "It read the whole list of songs first. Now it reads what is on the screen."), (ME, "How long now?"), (IT, "Four tenths of a second, before it was two.")],
 "release page": [(ME, "Put the newest one first"), (IT, "The newest is on top, and the older ones fold away by year."), (ME, "Can I link to one of them?"), (IT, "Each has an address of its own now.")],
 "big uploads": [(ME, "It starts over when the train goes into a tunnel"), (IT, "It goes on with the piece that was missing."), (ME, "How large is a piece?"), (IT, "Eight megabytes, so at most that is sent twice.")],
 "keyboard": [(ME, "Escape closes the note and my text is gone"), (IT, "Escape keeps the text now, and closes only what lies above it."), (ME, "And Command Z after that?"), (IT, "It takes back the last change, even after the note was closed.")],
}
SENT = {"label overlap": ("rivers", "The river stops before the name"), "night colors": ("coast", "The coast at night"), "bike routes": ("climb", "Both ways, and how high they climb"), "image sizes": ("weights", "What the front page weighs"), "volume jumps": ("wave", "Two songs of one album"), "playlists": ("covers", "The covers in their order"), "print styles": ("paper", "The page about folders, on paper")}
# Which session said something when: the day of the seven, and the clock.
WEEK = """
webhook retries|0/09:21 0/09:37 0/10:01 0/10:11
full text|0/09:44 0/09:55 0/10:16 0/10:24
gapless albums|0/10:11 0/10:26 0/10:49 0/10:55
bike routes|0/14:02 0/14:09 0/14:22 0/14:35 0/14:58
new addresses|0/14:17 0/14:26 0/14:50 0/15:02 0/15:15 0/15:24
slow start|1/09:25 1/09:32 1/09:42 1/09:56
release page|1/09:33 1/09:41 1/09:49 1/10:05
big uploads|1/10:06 1/10:17 1/10:28 1/10:41
keyboard|1/14:02 1/14:13 1/14:27 1/14:34
volume jumps|1/14:15 1/14:22 1/14:38 1/14:53 1/15:02
refund mail|1/14:37 1/14:51 1/15:15 1/15:28
sync notes|1/14:49 1/14:56 1/15:11 1/15:19
print styles|2/09:19 2/09:28 2/09:43 2/10:00
offline tiles|2/09:36 2/09:53 2/10:08 2/10:19
shared notes|2/10:08 2/10:19 2/10:31 2/10:42
label overlap|2/13:56 2/14:06 2/14:31 2/14:48 2/15:06
checkout copy|2/14:06 2/14:17 2/14:30 2/14:37
audit trail|2/14:27 2/14:41 2/15:04 2/15:14
page breaks|3/09:16 3/09:30 3/09:50 3/10:03
invoice pdf|3/09:46 3/09:56 3/10:16 3/10:25
sleep timer|3/10:11 3/10:25 3/10:45 3/10:54
playlists|3/13:50 3/14:03 3/14:21 3/14:27 3/14:44
old coupons table|3/14:17 3/14:26 3/14:45 3/14:56
scale bar|3/14:26 3/14:39 3/15:00 3/15:10
zoom steps|3/14:57 3/15:11 3/15:33 3/15:43
two languages|3/20:01 3/20:17 3/20:36 3/20:53
import from csv|4/09:12 4/09:23 4/09:40 4/09:48
night colors|4/09:46 4/10:02 4/10:17 4/10:31 4/10:51
login test|4/10:03 4/10:17 4/10:27 4/10:41
version two|4/13:51 4/14:04 4/14:19 4/14:31
rate limiter|5/09:26 5/09:39 5/09:59 5/10:06
stock count|5/09:46 5/09:56 5/10:15 5/10:24
page footer|5/10:04 5/10:17 5/10:25 5/10:36
image sizes|5/14:02 5/14:09 5/14:18 5/14:28 5/14:38
full text|5/14:14 5/14:22 5/14:30 5/14:41
gapless albums|5/14:34 5/14:46 5/15:04 5/15:13
tax rounding|5/14:51 5/14:57 5/15:11 5/15:20
new addresses|6/09:26 6/09:33 6/09:55 6/10:05 6/10:13 6/10:26
slow start|6/09:43 6/09:55 6/10:08 6/10:20
release page|6/10:14 6/10:29 6/10:44 6/10:58
big uploads|6/14:01 6/14:11 6/14:21 6/14:33
keyboard|6/14:10 6/14:26 6/14:51 6/15:04
coupon codes|6/14:29 6/14:45 6/14:52 6/14:59
"""
FIRST = datetime(2026, 12, 18)
NOW = FIRST + timedelta(days=6, hours=15, minutes=20)

events = {it: [] for it in talks}   # by session: when, who, what, and the picture that was sent
def bout(name, times):
    said = list(AGAIN[name] if events[name] and name in AGAIN else talks[name][2])
    while len(said) < len(times) and name not in SENT: said += talks[name][2]
    for n, at in enumerate(times):
        is_sent = n >= len(said) or name in SENT and n == len(times) - 1 and len(times) > 4
        if is_sent: events[name].append((at, IT, SENT[name][1], SENT[name][0]))
        else: events[name].append((at, *said[n], None))
def of_week(days):
    for line in WEEK.strip().split("\n"):
        name, times = line.split("|")
        times = [FIRST + timedelta(days=int(it[0]), hours=int(it[2:4]), minutes=int(it[5:7]), seconds=7 * n) for n, it in enumerate(times.split())]
        if name == "print styles": times.append(times[-1] + timedelta(minutes=16))
        if times[0] < FIRST + timedelta(days=days): bout(name, times)
last = FIRST + timedelta(days=6)
if kind == "week": of_week(7)
elif kind == "day":
    of_week(6)
    count = int(more); names = list(talks)[::-1][:count]
    # They begin one after the other, and each is at work for a few hours.
    for n, name in enumerate(names):
        begin = last + timedelta(hours=9, minutes=(n * 331 / count if count > 4 else n * 9) + n % 3, seconds=n)
        at = begin; times = []
        while at < min(NOW, begin + timedelta(minutes=150 if count > 4 else 320)):
            times.append(at); at += timedelta(minutes=[3, 7, 4, 11, 6, 17, 5][(len(times) + n) % 7])
        events[name] = []
        said = talks[name][2] + AGAIN.get(name, [])
        for k, at in enumerate(times): events[name].append((at, *said[k % len(said)], None))
elif kind == "long":
    of_week(6)
    at = last + timedelta(hours=13)
    page = " ".join(text for _, _, all in talks.values() for who, text in all if who == IT)
    events["scale bar"] = [(at, ME, "Meters or miles?", None), (at + timedelta(minutes=9), IT, "Both.", None)]
    events["sleep timer"] = [(at + timedelta(minutes=2), ME, "What does the timer do in every case? Tell me all of it", None), (at + timedelta(minutes=11), IT, page, None)]
    events["error texts"] = [(at + timedelta(minutes=4), ME, page[:620], None), (at + timedelta(minutes=12), IT, "All of them are in one file now.", None)]
elif kind in ("shots", "gone", "pages"):
    of_week(6)
    page = " ".join(text for _, _, all in talks.values() for who, text in all if who == IT)
    names = sorted({it[0] for it in SENT.values()})
    for n, name in enumerate(["scale bar", "sleep timer", "error texts", "full text"]):
        events[name] = [(last + timedelta(hours=13, minutes=k * 3, seconds=n * 20), IT, f"{k + 1}. {page[k * 40:]}" if kind == "pages" else f"Number {k + 1}", None if kind == "pages" else names[(k + n) % len(names)]) for k in range(40)]
elif kind == "given":
    of_week(6)
    # A page, a leaf and a document that are there, one that is gone, and links: more than a card has room for.
    at = last + timedelta(hours=14)
    events["page footer"] = [
        (at, ME, "Write down what we decided about the footer", None),
        (at + timedelta(minutes=6), IT, "It is on one page, with the three sizes.", "footer plan.pdf"),
        (at + timedelta(minutes=11), ME, "And as a page that I can open?", None),
        (at + timedelta(minutes=15), IT, "Here it is, and what I read for it: [How wide is a line](https://type.example.org/line), [Numbers in a table](https://tables.example.com/numbers), https://paper.example.net/margins and [Print colors](https://ink.example.org/).", None),
        (at + timedelta(minutes=21), IT, "The page itself.", "footer.html"),
        (at + timedelta(minutes=26), IT, "The older draft was put away.", "gone draft.pdf"),
        (at + timedelta(minutes=31), ME, "Good. We take the second size", None)]
elif kind == "month":
    of_week(7)
    week = {it: list(all) for it, all in events.items() if all}
    for back in range(1, 5):
        for it, all in week.items(): events[f"{it}~{back}"] = [(at - timedelta(days=7 * back), *rest) for at, *rest in all]
elif kind == "first":
    for n, name in enumerate(["search box", "stock count"]): bout(name, [last + timedelta(hours=14, minutes=20 + n * 6 + k * 11) for k in range(4)])

def document(name):
    """A page with a heading and lines, as HTML or as a PDF written by hand."""
    lines = ["Footer", "Three sizes, and one that stays.", "Small: the year alone.", "Middle: the year and two links.", "Large: all of it, in four columns."]
    if name.endswith(".html"): return ("<!doctype html><meta charset=utf-8><body style='font:28px sans-serif;margin:60px'><h1>" + "</h1><p>".join(lines[:2]) + "".join(f"<p>{it}" for it in lines[2:])).encode()
    drawn = "BT /F 40 Tf 60 700 Td (%s) Tj /F 20 Tf " % lines[0] + "".join("0 -50 Td (%s) Tj " % it for it in lines[1:]) + "ET"
    parts = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>", "<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R/Resources<</Font<</F 5 0 R>>>>>>", f"<</Length {len(drawn)}>>stream\n{drawn}\nendstream", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out, at = "%PDF-1.4\n", []
    for n, it in enumerate(parts): at.append(len(out)); out += f"{n + 1} 0 obj\n{it}\nendobj\n"
    return (out + f"xref\n0 {len(parts) + 1}\n0000000000 65535 f \n" + "".join(f"{it:010} 00000 n \n" for it in at) + f"trailer<</Size {len(parts) + 1}/Root 1 0 R>>\nstartxref\n{len(out)}\n%%EOF").encode()
stamp = lambda it: datetime.fromtimestamp(it.timestamp(), timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
rows = []
config = top + "/config"
for n, (name, all) in enumerate(events.items()):
    if not all: continue
    all.sort(key=lambda it: it[0])
    name = name.split("~")[0]
    repo, branch, _ = talks[name]
    cwd = f"{top}/{repo}"; os.makedirs(cwd, exist_ok=True)
    folder = f"{config}/projects/" + re.sub("[^A-Za-z0-9]", "-", os.path.realpath(cwd)); os.makedirs(folder, exist_ok=True)
    talk = f"{n + 1:08}-0000-4000-8000-000000000000"
    lines = []
    for count, (t, who, text, sent) in enumerate(all):
        if who == ME:
            lines.append({"type": "user", "promptSource": "typed", "timestamp": stamp(t), "message": {"id": f"m{count}", "role": "user", "content": [{"type": "text", "text": text}]}})
            continue
        if sent:
            path = f"{cwd}/{sent}" if "." in sent else f"{cwd}/{sent}.png"
            pathlib.Path(path).write_bytes(document(sent) if "." in sent else (letters / f"{sent}.png").read_bytes())
            lines.append({"type": "user", "timestamp": stamp(t - timedelta(seconds=4)), "toolUseResult": {"attachments": [{"path": path, "size": os.path.getsize(path)}]}, "message": {"content": [{"type": "tool_result", "content": "sent"}]}})
        lines.append({"type": "assistant", "timestamp": stamp(t), "message": {"id": f"n{count}", "role": "assistant", "content": [{"type": "text", "text": text}]}})
    path = f"{folder}/{talk}.jsonl"
    with open(path, "w") as out:
        for it in lines:
            if kind == "month": out.write(json.dumps({"type": "user", "timestamp": it["timestamp"], "message": {"role": "user", "content": [{"type": "tool_result", "content": "0123456789abcde " * int(float(more or 1) * 65536 / len(lines))}]}}) + "\n")
            out.write(json.dumps(it, ensure_ascii=False, separators=(",", ":")) + "\n")
    end = all[-1][0].timestamp()
    os.utime(path, (end, end))
    is_on = all[-1][0] > NOW - timedelta(hours=8)
    rows.append({"id": str(n + 1), "mark": f"mark-{n + 1}", "pid": n + 1, "started": 1, "program": "claude", "options": [], "cwd": cwd, "branch": branch, "label": name, "account": "work", "asks": False, "provider": None, "config": config, "conversation": talk, "place": cwd, "command": None, "spoke": False, "talks": True, "state": "running" if is_on else "closed", "ended": 0 if is_on else int(end * 1000), "asked": True, "told": True})
if kind == "given": os.unlink(next(pathlib.Path(top).glob("*/gone draft.pdf")))
if kind == "gone":
    for it in pathlib.Path(top).glob("*/*.png"):
        if it.parent != letters: it.unlink()
json.dump(rows, open(home + "/restore/sessions.json", "w"))
print(int(NOW.timestamp() * 1000))
