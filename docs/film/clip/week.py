"""The made-up week of the site's clip, as Claude Code would have written it down: python3 week.py HOME PERSON TALKS PICTURES
TALKS is week.LANG.txt: `# name | project | branch | on or past`, then `day hh:mm > what the person said` or `< what the agent said [picture]`; day 0 is seven days
back, 6 is today. Prints what is looked for, the clock of "now" in milliseconds, and a line for each conversation: name, project, branch, on or past, id, when it ended.
For examples/site_clip.rt."""
import json, os, pathlib, re, sys, time
from datetime import datetime, timedelta, timezone
from PIL import Image

home, person, talks, pictures = sys.argv[1:5]
FIRST = datetime(2026, 12, 18)
NOW = FIRST + timedelta(days=6, hours=15, minutes=20)
stamp = lambda it: datetime.fromtimestamp(it.timestamp(), timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
ms = lambda it: int(it.timestamp() * 1000)
def put(path, text): pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True); pathlib.Path(path).write_text(text)
def wide(name):
    """The film's pictures, as wide as a card is, so that they fill it and all of one is seen in the conversation."""
    it = Image.open(f"{pictures}/{name}.png").convert("RGB")
    if name == "covers":
        # Its twelve in two rows, and not in three.
        all = Image.new("RGB", (1240, 440), it.getpixel((5, 5)))
        for n in range(12): x, y = 30 + n % 4 * 200, 30 + n // 4 * 200; all.paste(it.crop((x, y, x + 180, y + 180)), (30 + n % 6 * 200, 30 + n // 6 * 200))
        return all
    top, low = {"coast": (90, 420), "rivers": (70, 400), "climb": (50, 480)}.get(name, (0, it.height))
    return it.crop((0, top, it.width, low))
def wrapped(text):
    rows = [""]
    for word in text.split(" "):
        if len(rows[-1]) + len(word) > 40: rows.append("")
        rows[-1] += (" " if rows[-1] else "") + word
    return "\r\n  ".join(rows)

wanted, all = "", []
for line in pathlib.Path(talks).read_text().split("\n"):
    if line.startswith("look for:"): wanted = line.split(":", 1)[1].strip()
    elif line.startswith("#"): all.append(([it.strip() for it in line[1:].split("|")], []))
    elif line.strip():
        day, clock, who, text = line.split(" ", 3)
        text, sent = re.fullmatch(r"(.*?)(?: \[(\w+)\])?", text).groups()
        all[-1][1].append((FIRST + timedelta(days=int(day), hours=int(clock[:2]), minutes=int(clock[3:])), who == ">", text, sent))

print(wanted); print(ms(NOW))
for n, ((name, repo, branch, state), said) in enumerate(all):
    cwd = f"{person}/{repo}"; put(f"{cwd}/.git/HEAD", f"ref: refs/heads/{branch}\n")
    talk = f"{n + 16:08x}-0000-4000-8000-000000000000"
    record = f"{person}/.claude/projects/" + re.sub("[^A-Za-z0-9]", "-", os.path.realpath(cwd)) + f"/{talk}.jsonl"
    lines, term = [], ""
    for k, (at, is_me, text, sent) in enumerate(said):
        if is_me: lines.append({"type": "user", "promptSource": "typed", "timestamp": stamp(at), "message": {"id": f"m{k}", "role": "user", "content": [{"type": "text", "text": text}]}})
        else:
            if sent:
                path = f"{cwd}/{sent}.png"; wide(sent).save(path)
                lines.append({"type": "user", "timestamp": stamp(at - timedelta(seconds=4)), "toolUseResult": {"attachments": [{"path": path, "size": os.path.getsize(path)}]}, "message": {"content": [{"type": "tool_result", "content": "sent"}]}})
            lines.append({"type": "assistant", "timestamp": stamp(at), "message": {"id": f"n{k}", "role": "assistant", "content": [{"type": "text", "text": text}]}})
        term += f"\x1b[90m>\x1b[m \x1b[1m{wrapped(text)}\x1b[m\r\n\r\n" if is_me else f"\x1b[32m\u25cf\x1b[m {wrapped(text)}\r\n\r\n"
    put(record, "".join(json.dumps(it, ensure_ascii=False, separators=(",", ":")) + "\n" for it in lines))
    # One whose last word is the person's is at work; of the others the turn ended a few minutes ago.
    is_over = not said[-1][1]
    put(f"{home}/term/{talk}", f"\x1b]7501;state={'done' if is_over else 'working'}\x07" + term)
    since = int(time.time() * 1000) - (n % 5 + 1) * 60_000
    last = lambda me: next((it[2] for it in reversed(said) if it[1] == me), "")
    put(f"{home}/facts/{talk}", json.dumps({"conversation": talk, "transcript": record, "is_over": is_over, "since": since, "asked": since - 60_000, "turns": 1, "said": last(False), "task": last(True)}, ensure_ascii=False))
    print("\t".join([name, repo, branch, state, talk, str(ms(said[-1][0]))]))
# The agent: a script that shows its words, says where its record is, as the hook does, and waits.
put(f"{home}/bin/claude", f"#!/bin/sh\nstty raw -echo\nfor id; do :; done\ncp {home}/facts/$id {home}/sessions/$TARAE_SESSION/battle.json\nexec tail -n +1 -f {home}/term/$id\n")
os.chmod(f"{home}/bin/claude", 0o755)
