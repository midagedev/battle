"""The week that the film of 0.4.1 looks back over, as Claude Code would write it down: python3 week.py HOME. All of it is made up (talks.txt, pictures.py).
Prints the time of the clock that is "now", and the one at which the line of the film had just been said, in milliseconds. For examples/film41_back.rt."""
import base64, json, os, pathlib, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone

home = sys.argv[1]
top = home + "/look"
os.makedirs(home + "/restore", exist_ok=True)

film = pathlib.Path(__file__).resolve().parent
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
# Three at a time begin and end together on most days, as each lane that opens or closes is empty for a moment. These are not in the talks of ⌘K: name, repository, branch, day, when it begins, how many minutes
# are between two lines, and these, the person's first.
LONG = """
release notes|site|main|1|10:14|40|Write down what is new|Seven things, the largest one first.|Two of them nobody will see|Then five.|Shorter|Five lines.
loud intros|player|main|1|10:31|40|Some songs begin with a bang|They fade in over a tenth of a second now.|Can one hear that?|Not with music. With a clap, a little.|Leave claps alone|Only what is louder than the rest fades.
receipt mails|shop|main|2|10:03|40|The receipt comes twice|One was sent by the old job. It is gone.|And the ones from last week?|Forty people had two. I made a list.|Write them one kind line|Here it is, in both languages.
print queue|api|queue|2|10:12|39|Jobs get lost when we restart|They were only in memory. Now they are written down first.|What if the disk is full?|Then it says so, and takes no new ones.|Try it with a full one|It said no at once, and lost nothing.
station names|maps|names|3|10:03|40|Two stations have the same name|They get their town after it, only where there are two.|Also on the small map?|There only the name, as the town is right there.|Show me the longest one|It takes two lines, and fits.
backup test|api|main|3|10:12|39|Has anybody tried the backup?|I set it up on an empty machine. Nine minutes.|Is everything there?|All but the pictures. They were never in it.|Then put them in|They are in it, and I tried it again.
lyrics|player|lyrics|4|10:03|40|The words run ahead of the song|By half a second, after each pause.|Why only then?|The clock went on while the song stood.|One clock for both, please|One clock. I paused it twenty times.
table of contents|site|main|4|10:12|39|Long pages need a list on top|It is made from the headings, two levels deep.|Short pages don't need one|Then only from five headings on.|Better|Eleven pages have one now.
gift cards|shop|gifts|5|10:03|40|Can one pay a part with a card?|Yes, and the rest in any other way.|What is left on it?|It is on the receipt, and on the card's page.|And if they send it back?|Then it goes to the card first.
shared folders|notes|folders|5|10:12|39|A folder for two people|Both see it at the same place, with one name.|Who may delete it?|Only who made it. The other one can leave.|Say that in the window|It says it, in one line.
ferry lines|maps|ferries|6|11:22|40|Ferries look like bridges|They are dashed now, and thinner.|In winter there are none|Those have a small note with the months.|Fine. All of them?|All thirty, from the timetable.
old phones|player|main|6|10:58|38|It stops on phones from 2019|It kept every cover it had shown.|How many does it need?|The last twelve. The others are read again.|Let it play for an hour|Two hours, and it still plays.
"""
SENT = {"label overlap": ("rivers", "The river stops before the name"), "night colors": ("coast", "The coast at night"), "bike routes": ("climb", "Both ways, and how high they climb"), "image sizes": ("weights", "What the front page weighs"), "volume jumps": ("wave", "Two songs of one album"), "playlists": ("covers", "The covers in their order"), "print styles": ("paper", "The page about folders, on paper")}
# Which session said something when: the day of the seven, and the clock.
WEEK = """
webhook retries|0/09:21 0/09:37 0/10:01 0/10:11
full text|0/09:44 0/09:55 0/10:16 0/10:24
gapless albums|0/10:11 0/10:26 0/10:49 0/10:55
bike routes|0/14:02 0/14:09 0/14:22 0/14:35 0/14:58
page breaks|0/14:17 0/14:26 0/14:50 0/15:02
big uploads|1/09:25 1/09:32 1/09:42 1/09:56
release page|1/09:33 1/09:41 1/09:49 1/10:05
night colors|1/14:03 1/14:12 1/14:27 1/14:36 1/15:12
new addresses|1/14:08 1/14:16 1/14:33 1/14:44 1/14:53 1/15:01
checkout copy|1/14:14 1/14:22 1/14:40 1/14:52
volume jumps|2/10:24 2/11:07 2/11:50 2/12:33 2/13:16
label overlap|3/10:24 3/11:07 3/11:50 3/12:33 3/13:16
playlists|4/10:24 4/11:07 4/11:50 4/12:33 4/13:16
image sizes|5/10:24 5/11:07 5/11:50 5/12:33 5/13:16
keyboard|6/14:10 6/14:26 6/14:51 6/15:04
coupon codes|6/14:29 6/14:45 6/14:52 6/14:59
"""
FIRST = datetime(2026, 12, 16)
NOW = FIRST + timedelta(days=6, hours=15, minutes=20)

long = [it.split("|") for it in LONG.strip().split("\n")]
for name, repo, branch, *_ in long: talks[name] = (repo, branch, [])
events = {it: [] for it in talks}   # by session: when, who, what, and the picture that was sent
for line in WEEK.strip().split("\n"):
    name, times = line.split("|"); said = talks[name][2]
    for n, it in enumerate(times.split()):
        at = FIRST + timedelta(days=int(it[0]), hours=int(it[2:4]), minutes=int(it[5:7]), seconds=7 * n)
        if n >= len(said): events[name].append((at, IT, SENT[name][1], SENT[name][0]))
        # What it says of the coast is said with a picture of it.
        elif name == "night colors" and n == 3: events[name].append((at, *said[n], "coast"))
        else: events[name].append((at, *said[n], None))

for name, _, _, day, begin, apart, *said in long:
    for n, it in enumerate(said): events[name].append((FIRST + timedelta(days=int(day), hours=int(begin[:2]), minutes=int(begin[3:]) + int(apart) * n, seconds=11 * n), (ME, IT)[n % 2], it, None))

stamp = lambda it: datetime.fromtimestamp(it.timestamp(), timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
rows = []
config = top + "/config"
for n, (name, all) in enumerate(events.items()):
    if not all: continue
    all.sort(key=lambda it: it[0])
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
            # What the front page weighs is a page that the agent wrote.
            file = "front-page.html" if sent == "weights" else f"{sent}.png"
            path = f"{cwd}/{file}"; pathlib.Path(path).write_bytes((letters / file).read_bytes())
            lines.append({"type": "user", "timestamp": stamp(t - timedelta(seconds=4)), "toolUseResult": {"attachments": [{"path": path, "size": os.path.getsize(path)}]}, "message": {"content": [{"type": "tool_result", "content": "sent"}]}})
        lines.append({"type": "assistant", "timestamp": stamp(t), "message": {"id": f"n{count}", "role": "assistant", "content": [{"type": "text", "text": text}]}})
    path = f"{folder}/{talk}.jsonl"
    with open(path, "w") as out:
        for it in lines: out.write(json.dumps(it, ensure_ascii=False, separators=(",", ":")) + "\n")
    end = all[-1][0].timestamp()
    os.utime(path, (end, end))
    is_on = all[-1][0] > NOW - timedelta(hours=8)
    rows.append({"id": str(n + 1), "mark": f"mark-{n + 1}", "pid": n + 1, "started": 1, "program": "claude", "options": [], "cwd": cwd, "branch": branch, "label": name, "account": "work", "asks": False, "provider": None, "config": config, "conversation": talk, "place": cwd, "command": None, "spoke": False, "talks": True, "state": "running" if is_on else "closed", "ended": 0 if is_on else int(end * 1000), "asked": True, "told": True})
json.dump(rows, open(home + "/restore/sessions.json", "w"))
print(int(NOW.timestamp() * 1000))
print(int((FIRST + timedelta(days=1, hours=14, minutes=44, seconds=40)).timestamp() * 1000))
