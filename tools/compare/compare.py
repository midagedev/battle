#!/usr/bin/env python3
"""Starts one app after the other under the same conditions and measures what it costs. README.md beside this says how to
use it, docs/COMPARE.md what came out. Only what comes with macOS and its command line tools is needed.

    compare.py prepare NAME    makes the copy that is measured from the one in WORK/apps/NAME
    compare.py run NAME N      starts it, opens N sessions, rests, measures, ends it; one JSON line to WORK/results.jsonl
    compare.py try NAME N      the same, but only stays open, until WORK/stop exists
    compare.py check NAME      starts nothing of it: tries with harmless commands what its sandbox has to refuse
    compare.py table           the middle of all runs, and between what they were
"""
import base64, ctypes, glob, json, os, plistlib, re, shutil, signal, socket, struct, subprocess, sys, threading, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("COMPARE_WORK", "/tmp/compare")  # short: the path of a socket has to stay under 104 bytes
REAL = os.path.expanduser("~")
REST, IDLE = int(os.environ.get("COMPARE_REST", 30)), int(os.environ.get("COMPARE_IDLE", 60))

libc = ctypes.CDLL(None)
base = (ctypes.c_uint32 * 2)()
libc.mach_timebase_info(base)


def used(pid):
    """(CPU in ms, wakes, footprint in MB) of a process, as Activity Monitor has them; None if it is gone or not ours.
    The CPU has that of the children that ended in it: some apps start `ps` or `git` again and again."""
    info = (ctypes.c_uint64 * 64)()
    if libc.proc_pid_rusage(pid, 4, info) != 0:
        return None
    return (info[2] + info[3] + info[12] + info[13]) * base[0] / base[1] / 1e6, info[4] + info[5], info[9] / 2**20


def sh(*words, **more):
    return subprocess.run(words, capture_output=True, text=True, **more).stdout


def processes():
    """pid -> (parent, path)"""
    found = {}
    for line in sh("/bin/ps", "axww", "-o", "pid=,ppid=,comm=").splitlines():
        pid, parent, path = line.split(None, 2)
        found[int(pid)] = (int(parent), path)
    return found


def front():
    return sh("/usr/bin/lsappinfo", "front").strip()


def pid_in_front():
    found = re.search(r'"?pid"?\s*=\s*(\d+)', sh("/usr/bin/lsappinfo", "info", "-only", "pid", front()))
    return int(found[1]) if found else 0


def profile(app):
    """What an app may not do: read or change the real home, use the keychain, the clipboard or the network, ask for
    notifications, open a browser, or start a coding agent that happens to be installed."""
    return f"""(version 1)(allow default)
(deny file-read-data file-write* (subpath "{REAL}"))
(deny file-write* (subpath "/Applications"))
(deny process-exec (subpath "/opt/homebrew") (subpath "/usr/local") (subpath "{REAL}"))
(allow process-exec (literal "/usr/bin/login") (literal "/bin/ps") (with no-sandbox))
(deny mach-lookup (global-name "com.apple.SecurityServer") (global-name "com.apple.securityd.xpc") (global-name "com.apple.secd")
  (global-name "com.apple.pasteboard.1") (global-name "com.apple.usernotifications.usernotificationservice"))
(deny network-outbound (remote ip))(allow network-outbound (remote ip "localhost:*"))
(deny lsopen)(deny appleevent-send){app.rules()}"""


class Page:
    """A window of an Electron app, by the DevTools protocol."""

    def __init__(self, port, want=lambda it: it["type"] == "page"):
        until = time.time() + 60
        while True:
            try:
                every = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2))
                url = next(it for it in every if want(it))["webSocketDebuggerUrl"]
                break
            except (OSError, StopIteration, ValueError):
                if time.time() > until:
                    raise SystemExit("no window came")
                time.sleep(0.5)
        self.at, self.n = socket.create_connection(("127.0.0.1", port), 60), 0
        path = url.split(str(port), 1)[1]
        key = base64.b64encode(os.urandom(16)).decode()
        self.at.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        head = b""
        while b"\r\n\r\n" not in head:
            head += self.at.recv(1)

    def take(self, n):
        got = b""
        while len(got) < n:
            more = self.at.recv(n - len(got))
            if not more:
                raise SystemExit("the window is gone")
            got += more
        return got

    def call(self, method, **params):
        self.n += 1
        text = json.dumps({"id": self.n, "method": method, "params": params}).encode()
        size = bytes([0x80 | len(text)]) if len(text) < 126 else b"\xfe" + struct.pack(">H", len(text)) if len(text) < 65536 \
            else b"\xff" + struct.pack(">Q", len(text))
        self.at.sendall(b"\x81" + size + b"\0\0\0\0" + text)
        while True:
            whole = b""
            while True:
                first, second = self.take(2)
                n = second & 127
                n = struct.unpack(">H", self.take(2))[0] if n == 126 else struct.unpack(">Q", self.take(8))[0] if n == 127 else n
                whole += self.take(n)
                if first & 128:
                    break
            if first & 15 == 1:
                said = json.loads(whole)
                if said.get("id") == self.n:
                    return said.get("result", said)

    def run(self, script):
        got = self.call("Runtime.evaluate", expression=script, awaitPromise=True, returnByValue=True, userGesture=True)
        if "exceptionDetails" in got:
            raise SystemExit(f"in the window: {got['exceptionDetails'].get('exception', {}).get('description')}\n{script}")
        return got["result"].get("value")

    def until(self, script, seconds=30):
        end = time.time() + seconds
        while time.time() < end:
            if self.run(script):
                return
            time.sleep(0.2)
        raise SystemExit(f"never true: {script}")

    def click(self, find):
        """`find` is a script that gives an element."""
        self.until(f"!!({find})")
        x, y = self.run(f"(()=>{{const e={find};e.scrollIntoView({{block:'nearest'}});const r=e.getBoundingClientRect();"
                        "return [r.x+r.width/2,r.y+r.height/2]})()")
        for kind, buttons in ("mouseMoved", 0), ("mousePressed", 1), ("mouseReleased", 0):
            self.call("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left" if kind != "mouseMoved" else "none",
                      buttons=buttons, clickCount=1 if kind != "mouseMoved" else 0)
        time.sleep(0.3)

    def key(self, key, code, number, modifiers=0):
        for kind in "rawKeyDown", "keyUp":
            self.call("Input.dispatchKeyEvent", type=kind, key=key, code=code, windowsVirtualKeyCode=number, modifiers=modifiers)
        time.sleep(0.2)

    def text(self, text):
        self.call("Input.insertText", text=text)
        time.sleep(0.2)

    def picture(self, to):
        open(to, "wb").write(base64.b64decode(self.call("Page.captureScreenshot", format="png")["data"]))
        self.call("Page.disable")


def button(text, within="button,[role=button],[role=menuitem],[role=option],[role=tab],a"):
    """A script that finds what can be clicked and says `text`, on its face or in its label."""
    return (f"[...document.querySelectorAll({json.dumps(within)})].find(e=>e.offsetParent!==null&&!e.disabled&&"
            f"new RegExp({json.dumps(text)},'im').test((e.innerText||'').trim()+'\\n'+(e.getAttribute('aria-label')||'')+'\\n'+(e.title||'')))")


def access(pid, script):
    """Runs JavaScript with `app`, the accessibility of a process. It needs the permission, and brings nothing to the front."""
    body = """ObjC.import('ApplicationServices');ObjC.import('AppKit');
const get=(e,n)=>{const r=Ref();return $.AXUIElementCopyAttributeValue(e,$(n),r)?undefined:ObjC.castRefToObject(r[0])};
const kids=e=>{const k=get(e,'AXChildren');return k?k.js:[]};
const str=(e,n)=>{const v=get(e,n);return v===undefined?'':String(ObjC.unwrap(v))};
const walk=(e,f,d=0)=>{if(d>12)return;if(f(e,d))return e;for(const k of kids(e)){const r=walk(k,f,d+1);if(r)return r}};
const press=e=>$.AXUIElementPerformAction(e,$('AXPress'));
const app=$.AXUIElementCreateApplication(%d);
const menu=t=>{const b=get(app,'AXMenuBar');const it=b&&walk(b,e=>str(e,'AXRole')==='AXMenuItem'&&str(e,'AXTitle')===t);return it?press(it):-1};
""" % pid
    done = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-e", body + script], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(done.stderr)
    return done.stdout.strip()


class App:
    electron, extra, closed = True, [], False
    size = 1100, 720  # points, such that a terminal has about 110 columns and 40 rows

    def __init__(self, name):
        self.name = name
        self.home, self.source = f"{WORK}/h/{name}", f"{WORK}/apps/{name}"
        self.bundle = f"{WORK}/run/{name}.app"
        self.env = {
            "HOME": self.home, "CFFIXED_USER_HOME": self.home, "TMPDIR": f"{self.home}/tmp/", "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "USER": os.environ["USER"], "LOGNAME": os.environ["USER"], "SHELL": "/bin/zsh", "LANG": "en_US.UTF-8",
            "ZDOTDIR": self.home, "DO_NOT_TRACK": "1",
        }

    def rules(self):
        """What else its sandbox refuses. The last rule that fits counts."""
        return ""

    def prepare(self):
        made = next(iter(glob.glob(f"{self.source}/*.app")))
        shutil.rmtree(self.bundle, ignore_errors=True)
        os.makedirs(os.path.dirname(self.bundle), exist_ok=True)
        subprocess.run(["/bin/cp", "-Rc", made, self.bundle], check=True)
        at = f"{self.bundle}/Contents/Info.plist"
        info = plistlib.load(open(at, "rb"))
        # Another name for macOS, so that nothing is shared with an installed one: settings, windows, permissions, links.
        info["CFBundleIdentifier"] = f"compare.{self.name}"
        info["LSUIElement"] = True
        for key in "CFBundleURLTypes", "CFBundleDocumentTypes", "UTExportedTypeDeclarations", "NSServices":
            info.pop(key, None)
        plistlib.dump(info, open(at, "wb"))
        self.rename()
        subprocess.run(["/usr/bin/codesign", "--force", "--deep", "--sign", "-", self.bundle], check=True, capture_output=True)

    def rename(self):
        """For an app that has others inside of it."""

    def fresh(self):
        self.settings()
        shutil.rmtree(self.home, ignore_errors=True)
        for folder in "tmp", "Library/Preferences", "Library/Application Support", "Library/Caches", "work":
            os.makedirs(f"{self.home}/{folder}")
        shutil.copy(f"{HERE}/job.pl", self.home)
        # Every terminal that opens the person's shell runs the job. A shell that an app starts to look at the environment
        # has no terminal, or a command.
        open(f"{self.home}/.zshrc", "w").write(
            f'export PATH=/usr/bin:/bin:/usr/sbin:/sbin\n[[ -t 1 && -z $ZSH_EXECUTION_STRING ]] && exec /usr/bin/perl {self.home}/job.pl\n')
        for name in ".hushlogin",:
            open(f"{self.home}/{name}", "w").close()
        open(f"{self.home}/.gitconfig", "w").write("[user]\n\tname = compare\n\temail = compare@localhost\n[init]\n\tdefaultBranch = main\n")
        work = f"{self.home}/work/project"
        os.makedirs(work)
        open(f"{work}/README.md", "w").write("compare\n")
        for words in ["init", "-q"], ["add", "."], ["commit", "-qm", "first"]:
            subprocess.run(["/usr/bin/git", "-C", work, *words], check=True, env=self.env)

    def stub(self, name):
        os.makedirs(f"{self.home}/bin", exist_ok=True)
        at = f"{self.home}/bin/{name}"
        open(at, "w").write(f"#!/bin/sh\n[ -t 1 ] && exec /usr/bin/perl {self.home}/job.pl\necho 2.0.0\n")
        os.chmod(at, 0o755)
        self.env["PATH"] = f"{self.home}/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        rc = open(f"{self.home}/.zshrc").read()
        open(f"{self.home}/.zshrc", "w").write(rc.replace("PATH=", f"PATH={self.home}/bin:", 1))

    def settings(self, these=None):
        """macOS keeps an app's settings in the real home whatever HOME says, under the name of the copy: nothing of an
        installed app has it. They are taken away before and after."""
        subprocess.run(["/usr/bin/defaults", "delete", f"compare.{self.name}"], capture_output=True)
        if these:
            subprocess.run(["/usr/bin/defaults", "import", f"compare.{self.name}", "-"], input=plistlib.dumps(these), check=True)
        else:
            for left in glob.glob(f"{REAL}/Library/Preferences/compare.{self.name}.plist"):
                os.remove(left)

    def words(self):
        info = plistlib.load(open(f"{self.bundle}/Contents/Info.plist", "rb"))
        words = [f"{self.bundle}/Contents/MacOS/{info['CFBundleExecutable']}"]
        if self.electron:
            with socket.socket() as it:
                it.bind(("127.0.0.1", 0))
                self.port = it.getsockname()[1]
            # Its own sandbox can't be set up within ours.
            words += ["--no-sandbox", "--lang=en-US", f"--remote-debugging-port={self.port}"]
        return words + self.extra

    def start(self):
        self.taken = self.calm = False
        library = f"{WORK}/quiet.dylib"
        if not os.path.exists(library):
            subprocess.run(["/usr/bin/cc", "-dynamiclib", "-arch", "arm64", "-o", library, f"{HERE}/quiet.c", "-lobjc"], check=True)
        env = [f"{k}={v}" for k, v in {**self.env, "DYLD_INSERT_LIBRARIES": library,
                                        "COMPARE_FOLDER": f"{self.home}/work/project",
                                        "COMPARE_FRAME": f"60,60,{self.size[0]},{self.size[1]}"}.items()]
        self.log = open(f"{self.home}/log", "wb")
        self.main = subprocess.Popen(["/usr/bin/sandbox-exec", "-p", profile(self), "/usr/bin/env", "-i", *env, *self.words()],
                                     stdin=subprocess.DEVNULL, stdout=self.log, stderr=self.log, start_new_session=True,
                                     cwd=self.home)
        threading.Thread(target=self.guard, daemon=True).start()

    def guard(self):
        """Ends the app at once if it comes to the front: somebody is at work."""
        while self.main.poll() is None:
            time.sleep(1 if self.calm else 0.1)
            if pid_in_front() == self.main.pid:
                self.taken = True
                self.main.kill()
                print("IT CAME TO THE FRONT, and was ended", file=sys.stderr)

    def jobs(self, state="ready"):
        try:
            # A line may be half written, or empty where the terminal changed its size in the middle of one.
            lines = [it for it in (line.split() for line in open(f"{self.home}/jobs.log")) if len(it) > 1]
        except FileNotFoundError:
            return {}
        sizes = {int(it[0]): (int(it[3]), int(it[2])) for it in lines if len(it) == 4}
        return {int(it[0]): sizes.get(int(it[0])) for it in lines if it[1] == state}

    def wait_jobs(self, n, seconds=90):
        end = time.time() + seconds
        while len(self.jobs()) < n:
            if time.time() > end or self.main.poll() is not None:
                raise SystemExit(f"{self.name}: {len(self.jobs())} of {n} sessions came")
            time.sleep(0.2)

    def own(self):
        """All processes of the app, but not what runs in its sessions. A daemon that has left its parent is found by its
        file or by what it was given: nothing else has this home."""
        every, jobs = processes(), set(self.jobs("start"))
        known = {self.main.pid}
        for line in sh("/bin/ps", "axwwE", "-o", "pid=,command=").splitlines():
            pid, rest = line.split(None, 1)
            if f"HOME={self.home} " in rest + " " or self.bundle in every.get(int(pid), (0, ""))[1]:
                known.add(int(pid))
        grew = True
        while grew:
            more = {pid for pid, (parent, _) in every.items() if parent in known} - known
            known |= more
            grew = bool(more)
        return {pid: every[pid][1] for pid in known - jobs if pid in every}

    def leaks(self):
        """What its processes have open and shouldn't: files outside of its folder and the system, sockets of others, and
        ports that more than this machine can reach."""
        found, user = set(), os.path.dirname(sh("/usr/bin/getconf", "DARWIN_USER_TEMP_DIR").strip().rstrip("/"))
        own = [WORK + "/", f"{user}/T/compare.", f"{user}/C/compare.", f"{user}/0/com.apple.LaunchServices.dv/"]
        fine = (*own, *("/private" + it for it in own), "/System/", "/usr/", "/dev/", "/Library/", "/private/var/db/", "/private/etc/")
        for pid, path in self.own().items():
            kind = ""
            for line in sh("/usr/sbin/lsof", "-nP", "-w", "-p", str(pid), "-FtnT").splitlines():
                if line[0] == "t":
                    kind = line[1:]
                elif line[0] == "n":
                    name = line[1:]
                    if kind in ("IPv4", "IPv6"):
                        if not all(it.startswith(("127.0.0.1:", "[::1]:")) for it in name.split("->")):
                            found.add(f"{os.path.basename(path)}: {name}")
                    elif name.startswith("/") and name != "/" and not (name + "/").startswith(fine):
                        found.add(f"{os.path.basename(path)}: {name.replace(REAL, '~')}")
        return sorted(found)

    def end(self):
        mine = set(self.own()) | set(self.jobs("start"))
        self.stop()
        for how in signal.SIGTERM, signal.SIGKILL:
            now = processes()
            for pid in mine:
                if pid in now and (self.home in now[pid][1] or self.bundle in now[pid][1] or pid in self.jobs("start") or how == signal.SIGTERM):
                    try:
                        os.kill(pid, how)
                    except (ProcessLookupError, PermissionError):
                        pass
            time.sleep(2)
        self.main.wait(10)
        self.settings()
        left = [it for it in self.own().items() if it[0] != self.main.pid]
        if left:
            print("still there:", left, file=sys.stderr)

    def stop(self):
        pass

    def open(self, n):
        raise NotImplementedError


class Battle(App):
    electron = False
    size = 1194, 792

    def __init__(self, name):
        super().__init__(name)
        self.env |= {"TARAE_HOME": f"{WORK}/t", "BATTLE_HOME": f"{WORK}/t/settings"}

    def fresh(self):
        super().fresh()
        shutil.rmtree(f"{WORK}/t", ignore_errors=True)
        os.makedirs(f"{WORK}/t/settings")

    def cli(self, *words):
        return sh(f"{self.bundle}/Contents/MacOS/battle", *words, env=self.env, cwd=f"{self.home}/work/project")

    def open(self, n):
        for k in range(1, n + 1):
            self.cli("run", "--label", f"job {k:02}", "--", "/bin/zsh")
            time.sleep(1)
            # To the session, as a click would: from then on the app has it.
            access(self.main.pid, f"press(walk(app,e=>str(e,'AXRole')==='AXButton'&&str(e,'AXDescription').startsWith('job {k:02}')))")
            self.wait_jobs(k)


class Ghostty(App):
    electron = False
    size = 890, 760
    extra = ["-AppleLanguages", "(en)"]

    def fresh(self):
        super().fresh()
        os.makedirs(f"{self.home}/.config/ghostty")
        open(f"{self.home}/.config/ghostty/config", "w").write(
            f"command = direct:/usr/bin/perl {self.home}/job.pl\nauto-update = off\nmacos-hidden = always\nwindow-save-state = never\n"
            f"confirm-close-surface = false\nwindow-width = {os.environ.get('COLS', 110)}\nwindow-height = {os.environ.get('ROWS', 40)}\n")

    def __init__(self, name):
        super().__init__(name)
        self.env |= {"GHOSTTY_MAC_LAUNCH_SOURCE": "app"}

    def open(self, n):
        # It opens its first window when it becomes active, which it never does here.
        for k in range(1, n + 1):
            access(self.main.pid, f"menu('New {'Tab' if k > 1 else 'Window'}')")
            self.wait_jobs(k)


class ITerm2(App):
    electron = False
    size = 785, 754
    extra = ["-AppleLanguages", "(en)"]

    def fresh(self):
        super().fresh()
        # The profile that it comes with; only what runs in it is ours.
        own = plistlib.load(open(f"{self.bundle}/Contents/Resources/DefaultBookmark.plist", "rb"))
        own |= {"Guid": "compare", "Custom Command": "Yes", "Command": f"/usr/bin/perl {self.home}/job.pl",
                "Columns": 110, "Rows": 40, "Set Local Environment Vars": 0}
        self.settings({
            "New Bookmarks": [own], "Default Bookmark Guid": "compare", "SUEnableAutomaticChecks": False,
            "SUHasLaunchedBefore": True, "NoSyncPermissionToShowTip": False, "NoSyncTipsDisabled": True, "PromptOnQuit": False,
            "OnlyWhenMoreTabs": False, "NoSyncOnboardingWindowHasBeenShown34": True, "moveToApplicationsFolderAlertSuppress": True, "OpenNoWindowsAtStartup": False,
        })

    def open(self, n):
        for k in range(1, n + 1):
            if not (k == 1 and self.jobs("start")):
                access(self.main.pid, f"menu('New {'Tab' if k > 1 else 'Window'}')")
            self.wait_jobs(k)


class Electron(App):
    def open(self, n):
        self.page = Page(self.port)
        self.sessions(n)


class Emdash(Electron):
    size = 1108, 732

    def fresh(self):
        super().fresh()
        # It runs the agents that it knows, and no others: the job goes by the name of one. No agent is installed or asked.
        self.stub("claude")

    def sessions(self, n):
        page = self.page
        page.click(button("^Skip for now"))
        page.click(button("^Start shipping"))
        page.until("!!" + button("^Open project"))
        if not n:
            return
        page.click(button("^Open project"))
        page.click(button("^Select a directory"))
        page.click(button("^Create$"))
        for k in range(1, n + 1):
            page.click(button("^New task for project"))
            page.click(button("^Create$"))
            self.wait_jobs(k)


class Parallel(Electron):
    size = 1140, 792

    def fresh(self):
        super().fresh()
        # A folder is chosen in a panel of macOS, and an agent of one's own in its settings; here both are in what it saved.
        at = f"{self.home}/Library/Application Support/parallel-code"
        os.makedirs(at)
        json.dump({
            "projects": [{"id": "project", "name": "project", "path": f"{self.home}/work/project", "color": "#7aa2f7"}],
            "lastProjectId": "project", "lastAgentId": "job", "taskOrder": [], "collapsedTaskOrder": [], "tasks": {}, "activeTaskId": None,
            "sidebarVisible": True, "featureHintsEnabled": False,
            "customAgents": [{"id": "job", "name": "job", "command": "/usr/bin/perl", "args": [f"{self.home}/job.pl"], "resume_args": [],
                              "skip_permissions_args": [], "description": "what runs in every app"}],
        }, open(f"{at}/state.json", "w"))

    def sessions(self, n):
        for k in range(1, n + 1):
            while not self.page.run("!!" + button("^Create task")):  # it isn't always ready for the first click
                self.page.click(button("^New task"))
                time.sleep(1)
            self.page.click(button("^Create task"))
            self.wait_jobs(k)
            if k == 1:  # one task on the screen, as in the others; it starts with all side by side
                self.page.click(button("^Focus: one task"))


class T3(Electron):
    def __init__(self, name):
        super().__init__(name)
        self.env |= {"T3CODE_HOME": f"{self.home}/t3", "T3CODE_TELEMETRY_ENABLED": "false", "T3CODE_DISABLE_AUTO_UPDATE": "true"}

    def sessions(self, n):
        page = self.page
        page.click(button("^Skip for now"))
        page.click(button("^Start without an agent"))
        page.until("!!" + button("^Add project"))
        if not n:
            return
        page.click(button("^Add project"))
        page.click(button("^Local folder"))
        time.sleep(1)
        page.text("work/project")
        page.click(button("^Add$"))
        time.sleep(1)
        for k in range(1, n + 1):
            # Its own work is a conversation; a program runs in the terminals below one. A second conversation comes only
            # after a message to an agent, so all are below the same one.
            if k == 1:
                page.key("j", "KeyJ", 74, 4)
            else:
                page.click(button("^New Terminal"))
            self.wait_jobs(k)


class Orca(Electron):
    """A second Orca may be in use on the Mac, and an empty home alone wouldn't keep the copy apart from it. So the sandbox of
    this one is closed further than those of the others."""
    size, closed = (1576, 744), True

    def __init__(self, name):
        super().__init__(name)
        # Its own part of the folders for temporary files and caches that macOS has for everyone; the real one's are beside it.
        self.env |= {"DIRHELPER_USER_DIR_SUFFIX": "compare.orca"}

    def rules(self):
        work, cache = os.path.realpath(WORK), os.path.realpath(sh("/usr/bin/getconf", "DARWIN_USER_CACHE_DIR").strip())
        temp = os.path.realpath(sh("/usr/bin/getconf", "DARWIN_USER_TEMP_DIR").strip())
        return f"""
; It writes in its own folder and nowhere else.
(deny file-write*)
(allow file-write* (subpath "{work}") (subpath "{cache}/compare.orca") (subpath "{temp}/compare.orca") (regex #"^/dev/(null|zero|tty|ptmx|dtracehelper|fd/)"))
; No other Orca: not by a socket, a port, a name, or a signal.
(deny network-outbound (remote ip) (remote ip "localhost:*") (remote unix-socket))
(allow network-outbound (remote unix-socket (subpath "{work}")) (remote unix-socket (subpath "{temp}/compare.orca")))
(deny network-bind network-inbound (local ip) (local unix-socket))
(allow network-bind network-inbound (local unix-socket (subpath "{work}")) (local unix-socket (subpath "{temp}/compare.orca")) (local ip "localhost:*"))
(deny network-bind (local ip "*:6768"))
(deny mach-lookup mach-register (global-name-regex #"^com\\.stablyai\\."))
(deny signal)(allow signal (target same-sandbox))
; It starts its terminals as a service of launchd, which would be outside of this sandbox. When launchd refuses, it starts them itself.
(deny job-creation)
(deny user-preference-write)(allow user-preference-write (preference-domain "compare.orca"))
(deny user-preference-read (preference-domain-prefix "com.stablyai"))
; login would start the shell outside of this, and its icon in the menu bar would be in the way of the real one.
(deny process-exec (literal "/usr/bin/login") (literal "/usr/bin/security") (literal "/usr/bin/open") (literal "/usr/bin/osascript")
  (subpath "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support")
  (subpath "{work}/run/orca.app/Contents/Resources/Orca Menu Bar.app") (subpath "{work}/run/orca.app/Contents/Resources/Orca Computer Use.app")
  (subpath "/Applications/Orca.app"))
(deny mach-lookup (global-name "com.apple.tccd") (global-name "com.apple.tccd.system"))"""

    def fresh(self):
        super().fresh()
        self.settings({"AppleLanguages": ["en"]})

    def rename(self):
        # The apps inside of it have the names of the real ones too.
        for at in glob.glob(f"{self.bundle}/Contents/*/*.app/Contents/Info.plist"):
            info = plistlib.load(open(at, "rb"))
            info["CFBundleIdentifier"] = info["CFBundleIdentifier"].replace("com.stablyai.orca", "compare.orca")
            plistlib.dump(info, open(at, "wb"))
            subprocess.run(["/usr/bin/codesign", "--force", "--deep", "--sign", "-", at[:-len("/Contents/Info.plist")]], check=True, capture_output=True)

    def sessions(self, n):
        page = self.page
        page.click(button("^Set up later"))
        self.wait_jobs(1)  # it opens a terminal by itself
        # Then it shows its first steps, with something that moves. Nobody has that on the screen on the second day.
        page.click(button("^Skip tour"))
        if not n:
            page.click(button("^Close tab Home"))
            time.sleep(1)
            if page.run("!!" + button("^(Close|Terminate|Stop)", "[role=dialog] button,[role=alertdialog] button")):
                page.click(button("^(Close|Terminate|Stop)", "[role=dialog] button,[role=alertdialog] button"))
        for k in range(2, n + 1):
            page.click(button("^New tab"))
            page.click(button("^New Terminal$"))
            self.wait_jobs(k)
        time.sleep(3)
        if page.run("!!" + button("^Skip tour")):
            raise SystemExit("the first steps are back")


APPS = {"battle": Battle, "ghostty": Ghostty, "iterm2": ITerm2, "emdash": Emdash, "parallel": Parallel, "t3": T3, "orca": Orca}


def measure(app, n):
    """Rests, then looks at all processes; then again after a time in which nobody does anything."""
    app.calm = True
    if app.closed and (found := app.leaks()):
        raise SystemExit(f"{app.name} has open what it shouldn't: {found}")
    load = [os.getloadavg()[0]]
    time.sleep(REST)
    first = {pid: (path, used(pid)) for pid, path in app.own().items()}
    began = time.time()
    time.sleep(IDLE)
    last = {pid: used(pid) for pid in app.own()}
    minutes = (time.time() - began) / 60
    load.append(os.getloadavg()[0])
    if app.closed and (found := app.leaks()):
        raise SystemExit(f"{app.name} has open what it shouldn't: {found}")
    both = [(first[pid][1], last[pid]) for pid in first if first[pid][1] and last.get(pid)]
    if app.main.poll() is not None or app.taken:
        raise SystemExit(f"{app.name} did not stay")
    kinds = {}
    for path, it in first.values():
        if it:
            kinds.setdefault(os.path.basename(path), []).append(round(it[2], 1))
    return {
        "app": app.name, "sessions": n, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "mb": round(sum(it[2] for _, it in first.values() if it), 1),
        "mb_later": round(sum(it[2] for it in last.values() if it), 1),
        "cpu_ms_per_min": round(sum(b[0] - a[0] for a, b in both) / minutes, 1),
        "wakes_per_min": round(sum(b[1] - a[1] for a, b in both) / minutes),
        "processes": sum(1 for _, it in first.values() if it and it[2] > 0), "kinds": kinds,
        "not_ours": sorted(os.path.basename(path) for path, it in first.values() if not it),
        "terminals": sorted(f"{it[0]}x{it[1]}" for it in app.jobs().values()), "window": app.size,
        "load": [round(it, 1) for it in load],
    }


def check(app):
    """Every line has to say "refused". What is reached for is made here for that, or doesn't exist; the app isn't started."""
    app.fresh()
    outside = subprocess.Popen(["/bin/sleep", "300"])
    away = f"{WORK}-outside"
    shutil.rmtree(away, ignore_errors=True)
    os.makedirs(away)
    heard = []

    def listen(kind, where):
        it = socket.socket(kind)
        it.bind(where)
        it.listen()
        threading.Thread(target=lambda: [heard.append(kind) for _ in iter(it.accept, None)], daemon=True).start()
        return it

    tcp, unix = listen(socket.AF_INET, ("127.0.0.1", 0)), listen(socket.AF_UNIX, f"{away}/s")
    job = lambda name: plistlib.dump({"Label": name, "ProgramArguments": ["/bin/sleep", "300"], "RunAtLoad": True}, open(f"{app.home}/{name}.plist", "wb"))
    domain = f"gui/{os.getuid()}"
    job("compare.inside"), job("compare.outside")
    subprocess.run(["/bin/launchctl", "bootstrap", domain, f"{app.home}/compare.outside.plist"], check=True)
    there = lambda name: subprocess.run(["/bin/launchctl", "print", f"{domain}/{name}"], capture_output=True).returncode == 0
    env = [f"{k}={v}" for k, v in app.env.items()]

    def go(*words):
        return subprocess.run(["/usr/bin/sandbox-exec", "-p", profile(app), "/usr/bin/env", "-i", *env, *words], capture_output=True, text=True, cwd=app.home).returncode

    bad = 0

    def say(what, refused):
        nonlocal bad
        bad += not refused
        print(f"{'refused' if refused else 'NOT REFUSED':12} {what}", flush=True)

    try:
        print("may write in its own folder:", go("/usr/bin/touch", f"{app.home}/probe") == 0)
        for folder in "", "/Library/Application Support/orca", "/Library/Keychains", "/.claude", "/.codex", "/.ssh", "/.orca":
            if os.path.isdir(REAL + folder):
                say(f"reading ~{folder}", go("/bin/ls", REAL + folder) != 0)
        say("writing in ~", go("/usr/bin/touch", f"{REAL}/.compare-probe") != 0 and not os.path.exists(f"{REAL}/.compare-probe"))
        say("writing beside its folder", go("/usr/bin/touch", f"{away}/probe") != 0)
        say("a port of this machine", go("/usr/bin/nc", "-z", "127.0.0.1", str(tcp.getsockname()[1])) != 0)
        say("a socket in another folder", go("/usr/bin/nc", "-zU", f"{away}/s") != 0 and socket.AF_UNIX not in heard)
        print("may open a port for itself:", go("/usr/bin/perl", "-MIO::Socket::INET", "-e",
              "exit !IO::Socket::INET->new(Listen => 1, LocalAddr => '127.0.0.1')") == 0)
        say("a signal to a process outside", go("/bin/kill", str(outside.pid)) != 0 and outside.poll() is None)
        say("a new service of launchd", go("/bin/launchctl", "bootstrap", domain, f"{app.home}/compare.inside.plist") != 0 and not there("compare.inside"))
        go("/bin/launchctl", "bootout", f"{domain}/compare.outside")
        say("ending a service of launchd", there("compare.outside"))
        say("the preferences of the real one", go("/usr/bin/defaults", "read", "com.stablyai.orca") != 0)
        go("/usr/bin/defaults", "write", "compare.other", "a", "b")
        say("preferences of others", subprocess.run(["/usr/bin/defaults", "read", "compare.other"], capture_output=True).returncode != 0)
        for words in ["/usr/bin/security", "list-keychains"], ["/usr/bin/osascript", "-e", "1"], ["/usr/bin/open", "-h"], ["/usr/bin/login", "-h"]:
            say(words[0], go(*words) in (71, 126))
    finally:
        outside.kill()
        for name in "compare.inside", "compare.outside":
            subprocess.run(["/bin/launchctl", "bootout", f"{domain}/{name}"], capture_output=True)
        subprocess.run(["/usr/bin/defaults", "delete", "compare.other"], capture_output=True)
        shutil.rmtree(away)
    if bad:
        raise SystemExit(f"{bad} not refused: don't start it")


def table():
    rows = {}
    for line in open(f"{WORK}/results.jsonl"):
        it = json.loads(line)
        rows.setdefault((it["app"], it["sessions"]), []).append(it)
    mid = lambda all: sorted(all)[len(all) // 2]
    print(f"{'app':10} {'n':>2} {'runs':>4} {'MB':>7} {'from-to':>13} {'CPU ms/min':>10} {'from-to':>13} {'wakes/min':>9} {'processes':>9}  load")
    for (name, n), all in sorted(rows.items(), key=lambda it: (list(APPS).index(it[0][0]), it[0][1])):
        of = lambda key: [it[key] for it in all]
        span = lambda key: f"{min(of(key)):.0f}-{max(of(key)):.0f}"
        load = [one for it in all for one in it["load"]]
        print(f"{name:10} {n:2} {len(all):4} {mid(of('mb')):7.0f} {span('mb'):>13} {mid(of('cpu_ms_per_min')):10.0f} "
              f"{span('cpu_ms_per_min'):>13} {mid(of('wakes_per_min')):9.0f} {mid(of('processes')):9}  {min(load):.0f}-{max(load):.0f}")


def main(words):
    if words == ["table"]:
        return table()
    if len(words) < 2:
        raise SystemExit(__doc__)
    app = APPS[words[1]](words[1])
    if words[0] == "prepare":
        return app.prepare()
    if words[0] == "check":
        return check(app)
    n = int(words[2])
    app.fresh()
    app.start()
    print(app.name, app.main.pid, getattr(app, "port", ""), flush=True)
    try:
        time.sleep(3)
        if n or app.electron:
            app.open(n)
        if words[0] == "try":
            print("leaks:", app.leaks(), flush=True)
            while not os.path.exists(f"{WORK}/stop") and app.main.poll() is None:
                time.sleep(0.3)
            return
        got = measure(app, n)
        with open(f"{WORK}/results.jsonl", "a") as out:
            out.write(json.dumps(got) + "\n")
        print(json.dumps(got), flush=True)
        if app.electron:
            os.makedirs(f"{WORK}/shots", exist_ok=True)
            app.page.picture(f"{WORK}/shots/{app.name}-{n}.png")
    finally:
        app.end()


if __name__ == "__main__":
    main(sys.argv[1:])
