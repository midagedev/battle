# A program for examples/torn.rt: torn.py KIND NAME. It draws as agents do, and what it can say of its own screen it writes down
# when the test asks it to be still.
import fcntl, os, random, select, signal, struct, sys, termios, time

kind, name = sys.argv[1:3]
home = os.environ["TARAE_HOME"]
rng = random.Random(name)
out = sys.stdout.buffer
WORDS = "the quick brown 한글도 있는 fox 漢字 jumps 😀 over ─│ lazy 가나다 dog".split()

def size():
    rows, cols = struct.unpack("HHHH", fcntl.ioctl(1, termios.TIOCGWINSZ, b"\0" * 8))[:2]
    return cols, rows

def wide(c): return 2 if ord(c) >= 0x1100 and not 0x2500 <= ord(c) < 0x2600 else 1

def line(cols, words=None):
    """Cells: (character, colour), and None after a wide one."""
    cells = []
    for word in (rng.choice(WORDS) for _ in range(words or rng.randrange(1, 40))):
        colour = rng.randrange(8)
        for c in word + " ":
            if len(cells) + wide(c) > cols: return cells
            cells.append((c, colour))
            if wide(c) == 2: cells.append(None)
    return cells

def put(cells, start=0):
    said, pen = "", None
    for cell in cells[start:]:
        if cell is None: continue
        if cell[1] != pen:
            pen = cell[1]
            said += f"\x1b[3{pen}m"
        said += cell[0]
    return said + "\x1b[0m"

def text(cells): return "".join(c[0] for c in cells if c).rstrip()

def write(said):
    data = said.encode()
    while data: data = data[os.write(1, data):]

changed = True
def winch(*_):
    global changed
    changed = True
    with open(f"{home}/{name}.sizes", "a") as f: f.write(f"{time.time() % 1000:.3f} {size()}\n")
signal.signal(signal.SIGWINCH, winch)
old = termios.tcgetattr(0)
raw = termios.tcgetattr(0)
raw[3] &= ~(termios.ICANON | termios.ECHO)
termios.tcsetattr(0, termios.TCSANOW, raw)

class Diff:
    """As an agent's renderer does: it knows what is on screen, writes only what differs, and all of it when the size is another."""
    def __init__(self, full): self.full, self.size, self.rows = full, None, []
    def anew(self):
        cols, rows = self.size
        self.rows = [line(cols) for _ in range(rows if self.full else rows + 20)]
        if self.full: write("\x1b[?2026h\x1b[2J" + "".join(f"\x1b[{n + 1};1H{put(r)}" for n, r in enumerate(self.rows)) + "\x1b[?2026l")
        else: write("\x1b[?2026h\x1b[2J\x1b[3J\x1b[H" + "\r\n".join(put(r) for r in self.rows) + "\x1b[?2026l")
    def step(self):
        global changed
        if changed:
            changed = False
            # As Node: a size that is there again by the time that one looks is no news.
            now = size()
            if now != self.size:
                self.size = now
                self.anew()
            return
        cols, rows = self.size
        said = "\x1b[?2026h" if rng.random() < .7 else ""
        if not self.full and rng.random() < .1:
            row = line(cols)
            self.rows.append(row)
            self.rows = self.rows[-rows:]
            said += "\r\n" + put(row)
        for _ in range(rng.randrange(1, 4)):
            up = rng.randrange(0, min(6 if not self.full else rows, rows))
            row = len(self.rows) - 1 - up
            new = line(cols, 6)
            had = self.rows[row]
            # Not in the middle of a wide one.
            at = rng.randrange(0, cols // 2)
            head = had[:at]
            while len(head) < at: head.append((" ", 0))
            if at < len(had) and had[at] is None: head[-1] = (" ", 0); fix = True
            else: fix = False
            cells = (head + new)[:cols]
            if len(head + new) > cols and (head + new)[cols] is None: cells[-1] = (" ", 0)
            self.rows[row] = cells
            start = at - 1 if fix else at
            where = f"\x1b[{row + 1};{start + 1}H" if self.full else (f"\x1b[{up}A" if up else "") + "\r" + (f"\x1b[{start}C" if start else "")
            said += where + put(cells, start) + ("" if len(cells) >= cols else "\x1b[K")
            if not self.full: said += (f"\x1b[{up}B" if up else "")
        # In two writes now and then, as a pipe does it.
        said += "\x1b[?2026l"
        cut = rng.randrange(len(said)) if rng.random() < .3 else 0
        if cut: write(said[:cut]); time.sleep(.002)
        write(said[cut:])
    def truth(self): return self.size, [text(r) for r in self.rows[-self.size[1]:]]

class Flood:
    def step(self):
        n = rng.randrange(1, 200)
        write("".join(put(line(300)) + "\r\n" for _ in range(n)))
    def truth(self): return None

class Shell:
    """Lines, wrapped by the terminal, and now and then a question answered on the same line."""
    def step(self):
        write(put(line(400)) + rng.choice(["\r\n", "\r", "\r\n\r\n", "\x1b[K\n", "\t", "\x1b[1A"]))
    def truth(self): return None

class Pictures(Shell):
    def step(self):
        if rng.random() < .1:
            import base64
            data = base64.b64encode(bytes(rng.randrange(256) for _ in range(20 * 10 * 3))).decode()
            write(f"\x1b_Ga=T,q=2,f=24,s=20,v=10,i={rng.randrange(1, 5)},c=8,r=3;{data}\x1b\\\r\n")
        else: super().step()

it = {"full": lambda: Diff(True), "main": lambda: Diff(False), "flood": Flood, "shell": Shell, "pictures": Pictures}[kind]()
pace = {"flood": .02}.get(kind, .012)
if kind == "full": write("\x1b[?1049h\x1b[?25l\x1b[?1004h")
if kind == "main": write("\x1b[?2004h\x1b[?25l\x1b[?1004h")
still = f"{home}/still"
said = ""
while True:
    if select.select([0], [], [], pace * rng.random() * 2)[0]: os.read(0, 4096)
    try: turn = open(still).read()
    except OSError: turn = ""
    if turn:
        # Only a new size is still heard.
        if changed and hasattr(it, "size"): it.step(); said = ""
        if turn != said:
            truth = it.truth()
            told = "" if truth is None else f"{truth[0][0]} {truth[0][1]}\n" + "\n".join(truth[1])
            open(f"{home}/{name}.new", "w").write(turn + "\n" + told)
            os.rename(f"{home}/{name}.new", f"{home}/{name}.truth")
            said = turn
        time.sleep(.01)
        continue
    # Now and then nothing for a while.
    if rng.random() < .01: time.sleep(rng.random() * .3)
    it.step()
