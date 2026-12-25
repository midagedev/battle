#!/usr/bin/env python3
"""The agent of the film about the conversation above the terminal: a made-up program in a real terminal, for examples/film_chat.rt. No model, no network.

agent.py run NAME       draws a prompt, a menu of commands, a mode and a question, and hears the keys that the terminal sends. $FILM_CLOCK has the film's time.
agent.py picture OUT    the made-up chart that the person had sent
agent.py video OUT      the made-up recording that the phone opens. Needs ffmpeg
"""
import base64, os, select, sys, termios, tty

DIM, BOLD, GREEN, AMBER, BLUE = "90", "1", "32", "33", "34"
COMMANDS = [("/clear", "Start over with an empty context"), ("/compact", "Make the context shorter"), ("/context", "Show what fills the context"), ("/export", "Save this conversation"),
            ("/resume", "Go on with an earlier one"), ("/review", "Review the changes")]
MODES = [("", ""), ("accept edits on", "35"), ("plan mode on", "36")]
OLD = ["$Read(gate/bucket.go)", "=96 lines", "$Write(gate/bucket_test.go)", "=58 lines", "$Bash(go test ./gate)", "=1 failed, as it should", "$Update(gate/limit.go)", "=52 added, 20 removed", "$Bash(go test ./gate)", "=ok  0.8 s",
       "$Read(import/nightly.go)", "=310 lines", "$Bash(k6 run burst.js)", "=900 requests a second with one key", "$Update(gate/limits.yaml)", "=2 added"]
# What it does while the person reads: one more line whenever so many seconds are over.
LIVE = ["$Bash(make test)"] + [f"={name:<11}{count} passed" for name, count in (("gate", 41), ("import", 38), ("billing", 57), ("accounts", 64), ("search", 29), ("webhooks", 52), ("export", 33), ("admin", 47), ("mail", 51))]
PHONE = [">Record the dashboard at midnight", "", "$Bash(k6 run burst.js)", "=900 requests a second", "$Bash(node record.js)", "=out/midnight.mp4", "", ".It holds."]
NAME = sys.argv[2] if len(sys.argv) > 2 else ""
FROM, EACH, READY = -1.0, 1.0, 9.4


def clock(last=[0.0]):
    try:
        with open(os.environ.get("FILM_CLOCK", "")) as file: last[0] = float(file.read())
    except (OSError, ValueError): pass
    return last[0]


class Agent:
    def __init__(self):
        self.typed, self.at, self.mode, self.sent, self.yes = "", 0, 0, None, None
        self.other = sys.argv[2:] != ["rate limiter"]

    def menu(self): return [it for it in COMMANDS if it[0].startswith(self.typed)] if self.typed.startswith("/") else []

    def asks(self, t): return self.sent is not None and t >= self.sent + 1.2 and self.yes is None

    def works(self, t): return NAME != "phone" and t < READY or self.sent is not None and not self.asks(t) and (self.yes is None or t < self.yes + 1.2)

    def hear(self, keys, t):
        for name, code in (("up", "\x1b[A"), ("down", "\x1b[B"), ("back", "\x1b[Z"), ("up", "\x1bOA"), ("down", "\x1bOB")):
            if code in keys:
                keys = keys.replace(code, "")
                if name == "back": self.mode = (self.mode + 1) % len(MODES)
                else: self.at = max(0, min(len(self.menu()) - 1, self.at + (1 if name == "down" else -1)))
        for key in keys:
            if self.asks(t):
                if key == "1": self.yes = t
            elif key == "\x7f": self.typed = self.typed[:-1]
            elif key == "\x15": self.typed, self.at = "", 0
            elif key == "\r":
                if self.typed and not self.typed.startswith("/"): self.sent, self.said, self.typed = t, self.typed, ""
            elif key >= " ": self.typed, self.at = self.typed + key, 0

    def lines(self, t):
        if NAME == "phone": return PHONE
        out = OLD + LIVE[:max(0, int((t - FROM) / EACH) + 1)]
        if t >= READY: out += ["", ".All 412 tests pass. It is ready for staging."]
        if self.sent is not None:
            out += ["", ">" + self.said, ""] + ["$Bash(make image)", "=built in 9 s"][:max(0, int((t - self.sent) / .4))]
        if self.yes is not None: out += ["$Bash(make deploy ENV=staging)"] + ["=3 of 3 healthy", "", ".It is on staging."][:max(0, int((t - self.yes) / .4))]
        return out

    def state(self, t):
        if self.other: return "idle" if NAME == "phone" else "working"
        if self.asks(t): return "blocked:kind=permission:msg=" + base64.b64encode(b"Deploy to staging?").decode()
        return "working" if self.works(t) else "idle"


def styled(line, wide):
    kind, rest = line[:1], line[1:]
    if kind == "$":
        name, more = rest.split("(", 1)
        return f"\x1b[{GREEN}m●\x1b[m \x1b[1m{name}\x1b[m({more}"[:wide + 30]
    if kind == "=": return f"  \x1b[{DIM}m└ {rest[:wide - 4]}\x1b[m"
    if kind == ".": return f"\x1b[{AMBER}m●\x1b[m {rest[:wide - 2]}"
    if kind == ">": return f"\x1b[{DIM}m›\x1b[m \x1b[1m{rest[:wide - 2]}\x1b[m"
    return ""


def drawn(it, t):
    wide, high = os.get_terminal_size()
    rule = f"\x1b[{DIM}m" + "─" * wide + "\x1b[m"
    if it.asks(t):
        below = [rule, " \x1b[1mDeploy to staging?\x1b[m", f"   \x1b[{DIM}mmake deploy ENV=staging\x1b[m", "", f" \x1b[{BLUE}m› 1. Yes\x1b[m", "   2. Yes, and don't ask again", "   3. No, tell it what to do instead"]
        cursor = None
    else:
        below = [rule, f"\x1b[{DIM}m›\x1b[m " + it.typed, rule]
        cursor = (high, 3 + len(it.typed))
        menu = it.menu()
        for n, (name, what) in enumerate(menu): below.append((f"  \x1b[{BLUE}m{name:<11}{what}\x1b[m" if n == it.at else f"  {name:<11}\x1b[{DIM}m{what}\x1b[m"))
        mode, colour = MODES[it.mode]
        if not menu: below.append(f"  \x1b[{colour}m⏵⏵ {mode}\x1b[m \x1b[{DIM}m(shift+tab)\x1b[m" if mode else f"  \x1b[{DIM}m? for shortcuts\x1b[m")
        cursor = (high - len(below) + 2, 3 + len(it.typed))
    head = it.lines(t)
    if it.works(t):
        spin = "✶✷✸✹✸✷"[int(max(t, 0) * 6) % 6]
        head += ["", f"!{spin} " + ("Testing… (1h 2m)" if t < READY else "Deploying…" if it.yes is not None else "Building…")]
    room = high - len(below) - 1
    head = [f"\x1b[{AMBER}m{line[1:]}\x1b[m" if line[:1] == "!" else styled(line, wide) for line in head][-room:]
    rows = [""] * (room - len(head)) + head + [""] + below
    return "\x1b[?2026h\x1b[?25l\x1b[H" + "\r\n".join(row + "\x1b[K" for row in rows) + (f"\x1b[{cursor[0]};{cursor[1]}H\x1b[?25h" if cursor else "") + "\x1b[?2026l"


def run():
    before = termios.tcgetattr(0)
    tty.setraw(0)
    it, shown, told = Agent(), None, None
    try:
        while True:
            t = clock()
            picture, state = drawn(it, t), it.state(t)
            if picture != shown: sys.stdout.write(picture)
            if state != told: sys.stdout.write(f"\x1b]7501;state={state}\x07")
            sys.stdout.flush()
            shown, told = picture, state
            if select.select([0], [], [], .006)[0]:
                keys = os.read(0, 256).decode()
                if not keys: return
                it.hear(keys, clock())
    finally: termios.tcsetattr(0, termios.TCSADRAIN, before)


def picture(out):
    from PIL import Image, ImageDraw, ImageFont
    import math, random
    rng, w, h = random.Random(4), 960, 640
    image = Image.new("RGB", (w, h), "#ffffff"); on = ImageDraw.Draw(image)
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 34)
    on.text((48, 30), "API latency, slowest 1%", fill="#222222", font=font)
    for n, name in enumerate(("4 s", "2 s", "0")): on.line((130, 130 + n * 190, w - 50, 130 + n * 190), fill="#dddddd", width=2); on.text((48, 110 + n * 190), name, fill="#777777", font=font)
    spikes, points = (260, 520, 780), []
    for x in range(130, w - 50, 4): points.append((x, 490 - sum(350 * math.exp(-((x - at) / 26) ** 2) for at in spikes) - rng.random() * 14))
    on.line(points, fill="#d23f31", width=6, joint="curve")
    for at, name in zip(spikes, ("Mon", "Tue", "Wed")): on.text((at - 60, 540), f"{name} 0:00", fill="#777777", font=font)
    image.save(out)


def video(out):
    from PIL import Image, ImageDraw, ImageFont
    import math, random, subprocess
    rng, w, h, count = random.Random(5), 900, 900, 150
    font, large = (ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size) for size in (32, 92))
    noise = [rng.random() for _ in range(w)]
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "30", "-i", "-", "-c:v", "libx264", "-g", "1", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for n in range(count):
        image = Image.new("RGB", (w, h), "#ffffff"); on = ImageDraw.Draw(image); part = n / (count - 1)
        until, minute = 60 + int(part * (w - 120)), int(part * 15) - 5
        on.text((60, 50), "API latency, slowest 1%", fill="#555555", font=font)
        on.text((60, 96), f"{80 + round(8 * noise[n // 5])} ms", fill="#111111", font=large)
        on.text((w - 60, 128), f"{23 if minute < 0 else 0}:{minute % 60:02}", fill="#555555", font=font, anchor="ra")
        for y in (300, 540, 780): on.line((60, y, w - 60, y), fill="#e3e3e3", width=2)
        on.line([(x, 780 - 440 * math.exp(-((x - 440) / 70) ** 2) - noise[x] * 5) for x in range(60, w - 60, 3)], fill="#f3c9c4", width=5)
        on.text((470, 330), "last night", fill="#d98f86", font=font)
        on.line([(x, 766 - noise[x] * 10) for x in range(60, max(until, 64), 3)], fill="#1f8a4c", width=8, joint="curve")
        on.ellipse((until - 12, 750, until + 12, 774), fill="#1f8a4c")
        ff.stdin.write(image.tobytes())
    ff.stdin.close()
    if ff.wait(): sys.exit(1)


if __name__ == "__main__": {"picture": lambda: picture(sys.argv[2]), "video": lambda: video(sys.argv[2])}.get(sys.argv[1], run)()
