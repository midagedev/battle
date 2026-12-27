"""remote-speed.py PROGRAM [CASE...]: how long a key takes to a session of another machine and back, over a made-up network.

Both machines are this Mac: an `sshd` of its own on 127.0.0.1, with keys made for the run, and between it and `ssh` a small program that
holds back what passes. Homes, keys and sessions are in a new folder under /tmp and gone afterwards. Nothing of the user's is read.

A case is RTT[,own|other|many][,rate=MBIT][,jitter=MS][,loss=PERCENT][,rest=SECONDS][,then=RTT], for example 50,other,rate=20. Without any it takes the
short list, a minute long. KEYS=N sets how many keys each way gets (60).
 own    the session that is typed in writes 2 MB a second by itself    other  another session on the same line writes all it can
 many   eleven others redraw a few KB ten times a second, as agents do    rest  so long nothing is typed before each key
 stop   no keys, but Ctrl-C at a program that writes all it can: until the shell is there again
 fill   no keys, but how many MB a second arrive of a program that writes all it can (the columns are MB/s, not ms)
 then   the round trip becomes this in the middle, as when a relay changes; what is said is from after it
 look   no keys, but joining a session with 10,000 lines above its screen, as when one goes to it: until all of it is there
The ways take turns, key by key, so that what else the Mac does hits all alike: `here` is the session without a network, `ssh` a plain
`ssh -tt`, `battle` the line as the app has it. ALSO="NAME=COMMAND" adds one that speaks the lines of `Child`; docs/ref/remote-speed.md.
OLD=PROGRAM adds the line of another build, and MIXED=1 with it the two lines of which one end is the other build's. What is said: middle, 95th of 100, worst, in ms, and `over`: the middle less the network's and ssh's.
"""
import atexit, ctypes, json, os, pty, random, select, shutil, signal, socket, struct, subprocess, sys, tempfile, threading, time, tty

NET = r"""
#include <arpa/inet.h>
#include <errno.h>
#include <math.h>
#include <fcntl.h>
#include <netinet/tcp.h>
#include <pthread/qos.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/event.h>
#include <sys/mman.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
/* net PORT TO FILE_OF_RTT_MS JITTER_MS LOSS_PERCENT MBIT: each piece leaves after half the round trip. A lost one is sent again after two round
   trips and 10 ms, as TCP does for a single one, and what is behind it waits, as in TCP. MBIT is a queue that holds a quarter of a MB. */
#define SEG 1448
#define QUEUE (256 << 10)
struct seg { double due, sent; int len, at; char bytes[SEG]; struct seg *next; };
struct way { int from, to, over; struct seg *first, *last; long held; double free_at, last_due; };
static double now(void) { struct timespec t; clock_gettime(CLOCK_UPTIME_RAW, &t); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }
static double rnd(void) { return drand48(); }
int main(int n, char **a) {
  (void)n; signal(SIGCHLD, SIG_IGN); signal(SIGPIPE, SIG_IGN); pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
  volatile double *way_there = mmap(0, 8, PROT_READ, MAP_SHARED, open(a[3], O_RDONLY), 0); double jitter = atof(a[4]), loss = atof(a[5]) / 100, rate = atof(a[6]) * 1e6 / 8 / 1e3; /* bytes per ms */
  int on = 1, l = socket(AF_INET, SOCK_STREAM, 0); struct sockaddr_in it = {0};
  setsockopt(l, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
  it.sin_family = AF_INET; it.sin_addr.s_addr = htonl(INADDR_LOOPBACK); it.sin_port = htons(atoi(a[1]));
  if (bind(l, (void *)&it, sizeof it) || listen(l, 64)) return 1;
  for (int c; (c = accept(l, 0, 0)) >= 0; close(c)) if (!fork()) {
    int s = socket(AF_INET, SOCK_STREAM, 0); it.sin_port = htons(atoi(a[2])); close(l);
    if (connect(s, (void *)&it, sizeof it)) return 1;
    int two[2] = {c, s}; srand48(getpid());
    /* Small, or the sockets themselves hold MBs, which no network does. */
    int room = 64 << 10;
    for (int i = 0; i < 2; i++) { setsockopt(two[i], IPPROTO_TCP, TCP_NODELAY, &on, sizeof on); fcntl(two[i], F_SETFL, O_NONBLOCK);
      if (rate) { setsockopt(two[i], SOL_SOCKET, SO_RCVBUF, &room, sizeof room); setsockopt(two[i], SOL_SOCKET, SO_SNDBUF, &room, sizeof room); } }
    struct way w[2] = {{c, s}, {s, c}};
    int clock = kqueue();
    for (;;) {
      fd_set r, o; FD_ZERO(&r); FD_ZERO(&o); double t = now(), wait = 1000;
      for (int i = 0; i < 2; i++) {
        struct way *y = &w[i]; double queued = rate && y->free_at > t ? (y->free_at - t) * rate : 0;
        if (!y->over) { if (y->held < (8 << 20) && queued < QUEUE) FD_SET(y->from, &r); else if (rate) { double at = (queued - QUEUE) / rate + 0.2; if (at < wait) wait = at; } }
        if (y->first) { if (y->first->due <= t) FD_SET(y->to, &o); else if (y->first->due - t < wait) wait = y->first->due - t; }
      }
      /* The time limit of select itself may be milliseconds late. */
      struct kevent k; struct timespec none = {0};
      EV_SET(&k, 1, EVFILT_TIMER, EV_ADD | EV_ONESHOT, NOTE_USECONDS | NOTE_CRITICAL, wait < 0.001 ? 1 : (long)(wait * 1e3), 0);
      kevent(clock, &k, 1, 0, 0, &none); FD_SET(clock, &r);
      if (select(FD_SETSIZE, &r, &o, 0, 0) < 0) return 1;
      if (FD_ISSET(clock, &r)) kevent(clock, 0, 0, &k, 1, &none);
      for (int i = 0; i < 2; i++) {
        struct way *y = &w[i]; t = now();
        while (!y->over && FD_ISSET(y->from, &r)) {
          struct seg *g = malloc(sizeof *g); int got = read(y->from, g->bytes, SEG);
          if (got <= 0) { free(g); if (got < 0 && (errno == EAGAIN || errno == EINTR)) break; return 0; }
          double rtt = *way_there, at = t; if (rate) { if (y->free_at < t) y->free_at = t; y->free_at += got / rate; at = y->free_at; }
          g->due = at + rtt / 2 + (jitter ? jitter * rnd() : 0) + (loss && rnd() < loss ? 2 * rtt + 10 : 0);
          if (g->due < y->last_due) g->due = y->last_due;
          y->last_due = g->due; g->len = got; g->at = 0; g->next = 0; y->held += got;
          if (y->last) y->last->next = g; else y->first = g;
          y->last = g; if (got < SEG || y->held > (8 << 20) || (rate && (y->free_at - t) * rate > QUEUE)) break;
        }
        while (y->first && y->first->due <= now()) {
          struct seg *g = y->first; int put = write(y->to, g->bytes + g->at, g->len - g->at);
          if (put < 0) { if (errno == EAGAIN || errno == EINTR) break; return 0; }
          g->at += put; y->held -= put; if (g->at < g->len) break;
          y->first = g->next; if (!y->first) y->last = 0; free(g);
        }
      }
    }
  }
}
"""

LETTERS = "abcdefgijknopqrstuvwxyz"  # Not those that end an escape sequence that a shell writes.
SHELL = ["/bin/zsh", "-f"]
INPUT, RESIZE, OUTPUT, PICTURE = 1, 2, 1, 4
SHORT = ["0", "0,other", "50", "50,other,rate=20"]
KEYS = int(os.environ.get("KEYS", "60"))
top = tempfile.mkdtemp(prefix="rs", dir="/tmp")
children = []


def hurry():
    # QOS_CLASS_USER_INTERACTIVE, as the window's thread has.
    ctypes.CDLL(None).pthread_set_qos_class_self_np(0x21, 0)


def start(words, **more):
    child = subprocess.Popen(words, **{"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, **more})
    children.append(child)
    return child


def port():
    with socket.socket() as it:
        it.bind(("127.0.0.1", 0))
        return it.getsockname()[1]


def until(what, seconds=10):
    end = time.time() + seconds
    while time.time() < end:
        if what():
            return
        time.sleep(0.02)
    raise SystemExit("remote-speed: waited in vain for " + (what.__doc__ or "something"))


class Machine:
    """A home with sessions. `far` is where the sessions are, and the others have a line to it."""

    def __init__(self, name, program):
        self.name, self.program, self.home = name, program, f"{top}/{name}"
        os.makedirs(self.home + "/settings")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("TARAE", "BATTLE"))} | {"TARAE_HOME": self.home, "BATTLE_HOME": self.home + "/settings", "PS1": "> "}

    def run(self, *words):
        done = subprocess.run([self.program, *words], env=self.env, capture_output=True, text=True, timeout=20)
        if done.returncode:
            raise SystemExit(f"remote-speed: {words}: {done.stderr}")
        return done.stdout.strip()

    def session(self, words=SHELL):
        return self.run("run", "--", *words)


class Way:
    """Something to type into. It is in a process of its own, which reads all the time as the app does, and measures."""

    def __init__(self, *arguments):
        self.orders, theirs = socket.socketpair()
        self.child = os.fork()
        if self.child == 0:
            for it in (signal.SIGTERM, signal.SIGINT):
                signal.signal(it, signal.SIG_DFL)
            self.orders.close()
            hurry()
            try:
                self.begin(*arguments)
                self.obey(theirs)
            except Exception as wrong:
                try:
                    theirs.sendall(f"!{type(self).__name__}: {wrong}\n".encode())
                except OSError:
                    pass
            finally:
                os._exit(0)
        theirs.close()
        self.answers = self.orders.makefile()

    def obey(self, orders):
        while True:
            if orders not in select.select([orders, self.fd()], [], [])[0]:
                self.read()
            else:
                words = orders.recv(1 << 16).decode().split()
                if not words:
                    return self.over()
                what = bytes.fromhex(words[1])
                took = 0.0
                if words[0] == "count":
                    took = self.count(int(what))
                elif words[0] == "type":
                    self.write(what)
                else:
                    begun = time.perf_counter()
                    self.write(what)
                    took = (time.perf_counter() - begun) * 1000 if self.sees(bytes.fromhex(words[2])) else float("inf")
                orders.sendall(f"{took}\n".encode())

    def sees(self, what, seconds=8):
        end, had = time.time() + seconds, b""
        while what not in had:
            if time.time() > end:
                return False
            if select.select([self.fd()], [], [], 1)[0]:
                had = had[-16:] + self.read()
        return True

    def count(self, seconds):
        end, got = time.time() + seconds, 0
        while (left := end - time.time()) > 0:
            if select.select([self.fd()], [], [], left)[0]:
                got += len(self.read())
        return got / seconds / 1e6

    # ---- From here on what the bench calls.

    def ask(self, *words):
        self.orders.sendall(" ".join(words).encode())
        line = self.answers.readline().strip()
        if not line or line[0] == "!":
            raise SystemExit("remote-speed: " + (line or "a way ended"))
        return float(line)

    def write_there(self, data):
        self.ask("type", data.hex())

    def until(self, data, seen):
        """Types, and says how many ms later that came which wasn't there before."""
        return self.ask("until", data.hex(), seen.hex())

    def close(self):
        # Others that were forked later have it too.
        self.orders.shutdown(socket.SHUT_RDWR)
        os.waitpid(self.child, 0)

    def over(self):
        pass


class Battle(Way):
    """A client of the daemon, or of the line to one, as `attach.rt` is."""

    def begin(self, path, session):
        self.socket = socket.socket(socket.AF_UNIX)
        self.socket.connect(path)
        self.socket.sendall((json.dumps({"id": 1, "method": "attach", "params": {"session": session, "cols": 120, "rows": 40, "history": 10000, "images": True}}) + "\n").encode())
        self.rest, self.head = b"", True

    def fd(self):
        return self.socket

    def write(self, data):
        self.socket.sendall(struct.pack("<BI", INPUT, len(data)) + data)

    def frames(self):
        got = self.socket.recv(1 << 16)
        if not got:
            raise OSError("the session's connection was closed")
        self.rest += got
        if self.head:
            at = self.rest.find(b"\n")
            if at < 0:
                return
            if b'"error"' in self.rest[:at]:
                raise OSError(self.rest[:at].decode())
            self.rest, self.head = self.rest[at + 1:], False
        at = 0
        while len(self.rest) - at >= 5:
            kind, size = struct.unpack_from("<BI", self.rest, at)
            if len(self.rest) - at - 5 < size:
                break
            yield kind, self.rest[at + 5:at + 5 + size]
            at += 5 + size
        self.rest = self.rest[at:]

    def read(self):
        return b"".join(body for kind, body in self.frames() if kind in (1, 2))


class Pty(Way):
    """A program at a terminal of its own, such as `ssh -tt`."""

    def begin(self, words, env):
        ours, theirs = pty.openpty()
        tty.setraw(theirs)
        struct_size = struct.pack("HHHH", 40, 120, 0, 0)
        import fcntl, termios
        fcntl.ioctl(theirs, termios.TIOCSWINSZ, struct_size)
        self.program = start(words, stdin=theirs, stdout=theirs, stderr=theirs, env=env, start_new_session=True)
        os.close(theirs)
        self.ours = ours

    def fd(self):
        return self.ours

    def write(self, data):
        while data:
            data = data[os.write(self.ours, data):]

    def read(self):
        return os.read(self.ours, 1 << 16)

    def over(self):
        self.program.kill()
        self.program.wait()


class Child(Way):
    """Another program's line, which measures for itself. It gets ADDRESS PORT KEYFILE SESSIONS, says a line when it is ready, and then answers
    each order with a line: `type HEX`, `until HEX HEX` with the ms, and `others HEX`, which is typed at all sessions but the first."""

    def __init__(self, words, env):
        self.program = start(words, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(f"{top}/child.txt", "ab"), env=env, text=True, bufsize=1)
        self.hear()

    def hear(self):
        line = self.program.stdout.readline().strip()
        if not line:
            raise SystemExit("remote-speed: the other program ended: " + open(f"{top}/child.txt").read()[-2000:])
        return float(line)

    def ask(self, *words):
        self.program.stdin.write(" ".join(words) + "\n")
        return self.hear()

    def close(self):
        self.program.stdin.close()
        try:
            self.program.wait(5)
        except subprocess.TimeoutExpired:
            self.program.kill()


def drained(path, sessions):
    """Keeps others attached, in a process of its own: they have their own threads in the app."""
    child = os.fork()
    if child == 0:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        try:
            all_of_them = [Battle.__new__(Battle) for _ in sessions]
            for one, session in zip(all_of_them, sessions):
                one.begin(path, session)
            while True:
                for it in select.select([one.socket for one in all_of_them], [], [])[0]:
                    if not it.recv(1 << 18):
                        os._exit(0)
        finally:
            os._exit(0)
    return child


def joined(path, session):
    """How long until the whole picture of it is there, in ms."""
    begun = time.perf_counter()
    it = Battle.__new__(Battle)
    it.begin(path, session)
    left = None
    while left is None or left > 0:
        for kind, body in it.frames():
            if kind == PICTURE:
                left = size = struct.unpack("<I", body[4:])[0]
            elif left:
                left -= len(body)
    it.socket.close()
    if size < 100_000:
        raise SystemExit(f"remote-speed: a picture of {size} bytes has no 10,000 lines")
    return (time.perf_counter() - begun) * 1000


class Bench:
    def __init__(self, program):
        hurry()
        os.chmod(top, 0o700)
        with open(f"{top}/net.c", "w") as it:
            it.write(NET)
        subprocess.run(["/usr/bin/cc", "-O2", "-w", "-o", f"{top}/net", f"{top}/net.c"], check=True)
        for name in ("host", "me"):
            subprocess.run(["/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "bench", "-f", f"{top}/{name}"], check=True)
        shutil.copy(f"{top}/me.pub", f"{top}/may")
        self.sshd = port()
        with open(f"{top}/sshd", "w") as it:
            it.write(f"Port {self.sshd}\nListenAddress 127.0.0.1\nHostKey {top}/host\nAuthorizedKeysFile {top}/may\nPidFile none\nStrictModes no\nUsePAM no\nPasswordAuthentication no\nKbdInteractiveAuthentication no\nMaxStartups 50\nMaxSessions 50\nLogLevel ERROR\n")
        start(["/usr/sbin/sshd", "-D", "-f", f"{top}/sshd"])
        rng = random.Random(1)
        # Digits in colours, as much as a build says, and hard to compress. No small letters but the `m` of a colour.
        with open(f"{top}/flood", "w") as it:
            for _ in range(4000):
                it.write("".join(f"\x1b[3{rng.randrange(8)}m{rng.randrange(10**9)} " for _ in range(8)) + "\r\n")
        self.far = Machine("far", program)
        self.nears = {"battle": Machine("near", program)}
        if os.environ.get("OLD"):
            self.nears["old"] = Machine("old", os.path.abspath(os.environ["OLD"]))
        self.there = {}
        if os.environ.get("MIXED"):
            old = self.nears["old"].program
            self.nears |= {"new-old": Machine("new-old", program), "old-new": Machine("old-new", old)}
            self.there = {"new-old": old, "old-new": program}
        self.also = [it.split("=", 1) for it in os.environ.get("ALSO", "").split(";") if it]
        self.config = f"-F none -i {top}/me -o IdentitiesOnly=yes -o IdentityAgent=none -o UserKnownHostsFile={top}/known -o StrictHostKeyChecking=accept-new -o LogLevel=ERROR".split()

    # The program that a machine has over there is its own.
    def link(self, near, net, there):
        words = [near.program, "link", "far", "--", "/usr/bin/ssh", "-T", "-p", str(net), *self.config]
        words += "-o BatchMode=yes -o ConnectTimeout=10 -o ForwardAgent=no -o ForwardX11=no -o ClearAllForwardings=yes -o Compression=yes -o EscapeChar=none".split()
        words += ["--", "127.0.0.1", f"env TARAE_HOME={self.far.home} BATTLE_HOME={self.far.home}/settings {there} bridge"]
        child = start(words, env=near.env, stderr=open(f"{top}/link.txt", "ab"))
        path = f"{near.home}/hosts/far/daemon.sock"

        def is_up():
            "the line"
            try:
                said = json.load(open(f"{near.home}/hosts/far/state"))
                return said["state"] == "up" and said["pid"] == child.pid
            except (OSError, ValueError):
                return False
        until(is_up, 30)
        return child, path

    def turn(self, rtt):
        with open(f"{top}/rtt", "r+b" if os.path.exists(f"{top}/rtt") else "wb") as it:
            it.write(struct.pack("d", rtt))

    def case(self, text):
        words = text.split(",")
        self.first = words[0]
        rtt, options = float(words[0]), dict(it.split("=") if "=" in it else (it, "") for it in words[1:])
        net = port()
        self.turn(rtt)
        proxy = start([f"{top}/net", str(net), str(self.sshd), f"{top}/rtt", options.get("jitter", "0"), options.get("loss", "0"), options.get("rate", "0")])

        def there():
            "the network"
            with socket.socket() as it:
                return it.connect_ex(("127.0.0.1", net)) == 0
        until(there)
        perl = f"perl -e 'undef $/; open F, \"{top}/flood\"; $_ = <F>; "
        pour = perl + "syswrite STDOUT, $_ while 1'"
        own = perl + "while (1) { syswrite STDOUT, substr $_, 40000 * int(rand 10), 40000; select undef, undef, undef, .02 }'"
        paint = perl + "while (1) { syswrite STDOUT, \"\\e[H\" . substr $_, 120 * int(rand 900), 3000; select undef, undef, undef, .1 }'"
        long = perl + "$t = $_; syswrite STDOUT, $t for 1..3; sleep 1000'"
        look = "look" in options
        others_do = pour if "other" in options else paint
        count_of_others = 1 if "other" in options else 11 if "many" in options else 0
        ways, links, drains, sessions = {}, [], [], []
        # The same for all: a shell as it is without anybody's settings.
        env = dict(os.environ, TERM="xterm-256color", PS1="> ")
        shell = ["/usr/bin/env", "PS1=> ", *SHELL]
        if not {"own", "stop", "fill"} & options.keys():
            sessions.append(self.far.session(["/bin/sh", "-c", long] if look else shell))
            ways["here"] = (Battle, self.far.home + "/daemon.sock", sessions[-1])
        # As it comes, `ssh -tt` sends keys only every 20 ms, so that nobody can tell from their times what is typed.
        for name, hides in () if look else (("ssh", "no"), ("ssh-usual", "yes")):
            ways[name] = (Pty, ["/usr/bin/ssh", "-tt", "-p", str(net), *self.config, "-o", f"ObscureKeystrokeTiming={hides}", "127.0.0.1", "exec env PS1='> ' TERM=xterm-256color /bin/zsh -f"], env)
        for name, near in self.nears.items():
            child, path = self.link(near, net, self.there.get(name, near.program))
            links.append(child)
            sessions.append(self.far.session(["/bin/sh", "-c", long] if look else shell))
            ways[name] = (Battle, path, sessions[-1])
            others = [self.far.session(["/bin/sh", "-c", others_do]) for _ in range(count_of_others)]
            sessions += others
            if others:
                drains.append(drained(path, others))
        for name, command in [] if look or "fill" in options else self.also:
            ways[name] = (Child, [*command.split(), "127.0.0.1", str(net), f"{top}/me", str(1 + count_of_others)], dict(env, BENCH=top))
        time.sleep(1)
        if look:
            times = {name: [] for name in ways}
            for _ in range(max(5, KEYS // 6)):
                for name, (_, path, session) in ways.items():
                    times[name].append(joined(path, session))
        else:
            times = self.keys({name: kind(*arguments) for name, (kind, *arguments) in ways.items()}, options, own, pour, others_do)
        for child in drains:
            os.kill(child, signal.SIGTERM)
            os.waitpid(child, 0)
        for it in links + [proxy]:
            it.terminate()
            it.wait()
        for it in sessions:
            self.far.run("kill", it)
        return times

    def keys(self, ways, options, own, pour, others_do):
        time.sleep(1.5)
        for way in ways.values():
            if isinstance(way, Child) and {"other", "many"} & options.keys():
                way.ask("others", (others_do + "\r").encode().hex())
            if "own" in options:
                way.write_there((own + " &\r").encode())
        time.sleep(1.5)
        times = {name: [] for name in ways}
        rest, rng = float(options.get("rest", "0")), random.Random(2)
        prompt = b"\x1b[?2004h"
        if "fill" in options:
            for name, way in ways.items():
                self.turn(float(self.first))
                way.write_there((pour + "\r").encode())
                way.ask("count", b"4".hex())
                if "then" in options:
                    self.turn(float(options["then"]))
                    way.ask("count", b"1".hex())
                times[name] = [way.ask("count", b"1".hex()) for _ in range(8)]
                way.write_there(b"\x03")
                way.ask("count", b"2".hex())
        elif "stop" in options:
            for _ in range(max(5, KEYS // 6)):
                for name, way in ways.items():
                    if times[name] and times[name][-1] == float("inf"):
                        continue  # It still writes.
                    way.write_there((pour + "\r").encode())
                    time.sleep(1)
                    times[name].append(way.until(b"\x03", prompt))
        else:
            for at in range(max(3, KEYS // 10) if rest else KEYS + 3):
                if at == 3 + KEYS // 3 and "then" in options:
                    self.turn(float(options["then"]))
                    times = {name: [] for name in ways}
                time.sleep(rest)
                for name, way in ways.items():
                    letter = LETTERS[at % len(LETTERS)].encode()
                    took = way.until(letter, letter)
                    if at >= 3 or rest:
                        times[name].append(took)
                    time.sleep(rng.uniform(0.005, 0.03))
        for way in ways.values():
            way.close()
        return times

    def end(self):
        for it in os.listdir(self.far.home + "/sessions") if os.path.isdir(self.far.home + "/sessions") else []:
            subprocess.run([self.far.program, "kill", it], env=self.far.env, capture_output=True, timeout=20)
        for it in reversed(children):
            if it.poll() is None:
                it.terminate()
        for it in [self.far, *self.nears.values()]:
            subprocess.run([it.program, "daemon", "stop"], env=it.env, capture_output=True, timeout=20)
        shutil.rmtree(top, ignore_errors=True)


def part(all_of_them, share):
    return sorted(all_of_them)[min(len(all_of_them) - 1, int(len(all_of_them) * share))]


def main():
    sys.stdout.reconfigure(line_buffering=True)
    bench = Bench(os.path.abspath(sys.argv[1]))
    atexit.register(bench.end)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    print(f"{'case':28}{'way':10}{'middle':>8}{'95%':>8}{'worst':>8}{'over':>8}   load")
    for text in sys.argv[2:] or SHORT:
        times = bench.case(text)
        rtt = float(text.split("then=")[1].split(",")[0] if "then=" in text else text.split(",")[0])
        plain = part(times["ssh"], 0.5) if "ssh" in times else rtt
        for name, all_of_them in times.items():
            middle = part(all_of_them, 0.5)
            over = "" if name in ("here", "ssh", "ssh-usual") or "fill" in text else f"{middle - plain:8.2f}"
            print(f"{text:28}{name:10}{middle:8.2f}{part(all_of_them, 0.95):8.2f}{max(all_of_them):8.2f}{over:>8}   {os.getloadavg()[0]:.1f}", flush=True)


main()
