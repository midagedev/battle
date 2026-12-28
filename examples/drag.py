# For examples/drag.rt. `drag.py draw`: a program that has all of its rows in the width it knows, and goes on writing single ones. Its
# title is how often it heard of a size, that size, and when. `drag.py line SECONDS FROM TO`: a socket that leads to another, later.
import fcntl, os, signal, socket, struct, sys, termios, threading, time, queue

def draw():
    heard, changed, size = 0, True, None
    def winch(*_):
        nonlocal heard, changed
        heard, changed = heard + 1, True
    signal.signal(signal.SIGWINCH, winch)
    write = lambda said: os.write(1, said.encode())
    row = lambda n, cols: f"\x1b[{n + 1};1H" + (f"{n} of {cols} " + "abcdefghij" * 40)[:cols]
    write("\x1b[?1049h\x1b[?25l")
    n = 0
    while True:
        if changed:
            changed = False
            now = struct.unpack("HHHH", fcntl.ioctl(1, termios.TIOCGWINSZ, b"\0" * 8))[:2]
            if now != size:
                rows, cols = size = now
                write("\x1b[?2026h\x1b[2J" + "".join(row(i, cols) for i in range(rows)) + "\x1b[?2026l")
            write(f"\x1b]2;{heard} {cols} {rows} {time.time() * 1000:.0f}\x07")
        n += 1
        write(row(n * 7 % rows, cols))
        time.sleep(.008)

def line(delay, near, far):
    server = socket.socket(socket.AF_UNIX)
    server.bind(near)
    server.listen(64)
    def lead(a, b):
        late = queue.Queue()
        def out():
            while True:
                due, data = late.get()
                time.sleep(max(0, due - time.time()))
                try:
                    if data: b.sendall(data); continue
                    b.shutdown(socket.SHUT_WR)
                except OSError: pass
                return
        threading.Thread(target=out, daemon=True).start()
        while True:
            try: data = a.recv(1 << 16)
            except OSError: data = b""
            late.put((time.time() + delay, data))
            if not data: return
    while True:
        a = server.accept()[0]
        b = socket.socket(socket.AF_UNIX)
        b.connect(far)
        for it in ((a, b), (b, a)): threading.Thread(target=lead, args=it, daemon=True).start()

if sys.argv[1] == "draw": draw()
else: line(float(sys.argv[2]), *sys.argv[3:])
