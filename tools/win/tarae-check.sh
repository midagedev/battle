#!/bin/bash
# tarae-check.sh: builds battle.exe on the Windows machine and tries there what a session promises, in about a
# minute. WIN_HOST, WIN_FOLDER and TARAE are as for tools/win/run.sh. It ends what it started, by number, and removes its files.
set -euo pipefail
if [ "${1:-}" != here ]; then
  BUILD=1 bash "$(dirname "$0")/run.sh" examples/win/lower.rt
  BUILD=1 bash "$(dirname "$0")/run.sh" src/win/main.rt
  ssh -o BatchMode=yes "$WIN_HOST" "cd '$WIN_FOLDER' && timeout 170 bash src/battle/tools/win/tarae-check.sh here"
  exit
fi
exec python3 -I - << 'PYTHON'
import json, os, re, shutil, subprocess, sys, time

EXE = "./b/battle.exe"
WHERE = subprocess.run(["wslpath", "-w", os.path.abspath(EXE)], capture_output=True, text=True).stdout.strip()
SYSTEM = "/mnt/c/Windows/System32/"
# With what a Korean user's folder has: a space, and letters beyond ASCII.
HOME = f"check {os.getpid()} 집"
env = dict(os.environ, TARAE_HOME=HOME, WSLENV="TARAE_HOME")
env.pop("TARAE_SESSION", None)
failed, seen, began = [], set(), time.time()

def windows(*argv, given=None, limit=30):
    it = subprocess.run(argv, input=given, stdin=None if given is not None else subprocess.DEVNULL, env=env,
                        capture_output=True, timeout=limit)
    return it.returncode, it.stdout.decode("utf-8", "replace").replace("\r\n", "\n"), it.stderr.decode("utf-8", "replace")

def tarae(*argv, **more):
    code, out, err = windows(EXE, *argv, **more)
    if code and not more.get("given") and "quiet" not in argv:
        last[:] = [code, err.strip()]
    return code, out

last = []

def check(what, ok, seen=""):
    print(("ok    " if ok else "FAIL  ") + what + ("" if ok else f"\n      saw: {seen!r} {last}"), flush=True)
    if not ok:
        failed.append(what)

def until(test, limit=10):
    end = time.time() + limit
    while True:
        value = test()
        if value or time.time() > end:
            return value
        time.sleep(0.1)

def run(*argv, options=()):
    code, out = tarae("run", *options, "--", *argv)
    name = out.strip()
    if code == 0:
        seen.add(get(name)["pid"])
    return name

def get(session):
    code, out = tarae("get", session)
    return json.loads(out) if code == 0 else {}

def screen(session, *more):
    return tarae("read", session, *more)[1]

def shows(session, text, limit=10):
    return until(lambda: re.search(text, screen(session), re.M), limit)

def type_line(session, text):
    return tarae("send", session, "--raw", text)

def ended(session, limit=10):
    return until(lambda: get(session).get("exit"), limit)

def alive(those):
    code, out, _ = windows(SYSTEM + "tasklist.exe", "/FO", "CSV", "/NH")
    there = {int(it) for it in re.findall(r'^"[^"]*","(\d+)"', out, re.M)}
    return those & there

def children():
    """Numbers of the processes that run our battle.exe, and of all below them. A number is given again, so a child has to
    be younger than its parent."""
    script = "Get-CimInstance Win32_Process | % { \"$($_.ProcessId) $($_.ParentProcessId) $($_.CreationDate.Ticks) $($_.ExecutablePath)\" }"
    _, out, _ = windows(SYSTEM + "WindowsPowerShell/v1.0/powershell.exe", "-NoProfile", "-Command", script)
    rows = [(int(a), int(b), int(c or 0), path) for a, b, c, path in re.findall(r"^(\d+) (\d+) (\d*) (.*)$", out, re.M)]
    found = {pid: born for pid, _, born, path in rows if path.lower() == WHERE.lower()}
    while True:
        more = {pid: born for pid, parent, born, _ in rows if pid not in found and born >= found.get(parent, born + 1)}
        if not more:
            seen.update(found)
            return set(found)
        found |= more

def daemon():
    return json.loads(tarae("daemon", "info")[1])

def clean_up():
    for line in tarae("ls")[1].splitlines():
        tarae("rm", json.loads(line)["id"], "--force")
    return tarae("daemon", "stop")

try:
    KOREAN = "한글 각힣 ㄱㅏ 😀 漢"
    cmd = run("cmd.exe", options=("--label", "shell", "--cols", "90", "--rows", "30"))
    check("cmd.exe starts and prompts", shows(cmd, r">$"), screen(cmd))
    check("ls has it", any(json.loads(it)["label"] == "shell" for it in tarae("ls")[1].splitlines()))
    type_line(cmd, f"echo [{KOREAN}]")
    check("Korean comes back from cmd.exe", shows(cmd, "^" + re.escape(f"[{KOREAN}]") + "$"), screen(cmd))
    type_line(cmd, "echo %TARAE_SESSION% %HOME%")
    check("it knows its session, and gets no HOME", shows(cmd, rf"^{cmd} %HOME%$"), screen(cmd))

    power = run("powershell.exe", "-NoLogo", "-NoProfile", options=("--cols", "90", "--rows", "30"))
    check("powershell starts and prompts", shows(power, r"^PS .*> ?$", 20), screen(power))
    type_line(power, "$a = '가나다라'; \"$a $($a.Length) $([int]$a[0])\"")
    check("Korean arrives in powershell as four letters", shows(power, "^가나다라 4 44032$"), screen(power))
    code, out = tarae("wait", power, "--timeout", "10000")
    check("wait returns once it is still", code == 0, out)

    tarae("resize", cmd, "101", "33")
    type_line(cmd, "cls & mode con")
    check("a new size arrives", shows(cmd, r": +33$") and shows(cmd, r": +101$"), screen(cmd))
    check("a wait for something that never comes ends", tarae("wait", "no-such")[0] != 0)

    for wanted in (0, 7, 256):
        it = run("cmd.exe", "/c", f"echo last words& exit {wanted}")
        check(f"exit code {wanted}, and its last words", ended(it) == {"code": wanted} and "last words" in screen(it),
              (get(it), screen(it)))
    code, out = tarae("run", "--", "no-such-program")
    check("a program that isn't there is refused", code != 0, out)

    with open("b/a script.cmd", "w", newline="\r\n") as script:
        script.write("@echo off\necho 1=%1\necho 2=%2\necho 3=%3\n")
    path = subprocess.run(["wslpath", "-w", "b"], capture_output=True, text=True).stdout.strip()
    it = run(path + "\\a script", "two words", "%OS%&echo no", "a|b>c")
    ended(it)
    check("a .cmd gets its arguments whole", all(x in screen(it) for x in ('1="two words"', '2="%OS%&echo no"', '3="a|b>c"')),
          screen(it))

    many = run("cmd.exe", "/c", "for /l %i in (1,1,20000) do @echo line %i of many", options=("--rows", "30"))
    check("20000 lines, and the last is there", ended(many, 60) and "line 20000 of many" in screen(many), get(many))

    ping = run("cmd.exe")
    shows(ping, r">$")
    type_line(ping, "ping -n 100 127.0.0.1")
    shows(ping, "127.0.0.1.*TTL")
    tarae("signal", ping, "INT")
    type_line(ping, "echo after")
    check("INT stops ping, and the shell goes on", shows(ping, "^after$"), screen(ping))
    type_line(ping, "ping -n 100 127.0.0.1")
    shows(ping, "after\n(.*\n)*.*127.0.0.1.*TTL")
    tarae("signal", ping, "QUIT")
    print("note  Ctrl-Break makes ping say its statistics:", bool(until(lambda: "Break" in screen(ping), 3)))
    below = children()
    tarae("signal", ping, "HUP")
    check("HUP ends the shell", ended(ping) == {"signal": 1}, get(ping))
    inner = run("cmd.exe", "/c", "ping -n 100 127.0.0.1")
    shows(inner, "127.0.0.1.*TTL")
    inner_pids = children() - below
    tarae("kill", inner)
    check("kill ends it with what it started", ended(inner) == {"signal": 1} and len(inner_pids) >= 3 and until(lambda: len(alive(inner_pids)) <= 1),
          (get(inner), alive(inner_pids)))

    hidden = run("cmd.exe")
    shows(hidden, r">$")
    type_line(hidden, "powershell -NoProfile -Command \"(Start-Process ping '-n 100 127.0.0.1' -WindowStyle Hidden -PassThru).Id\"")
    left = shows(hidden, r"^\d+$", 20)
    left = int(left[0]) if left else 0
    there = alive({left})
    seen.add(left)
    tarae("signal", hidden, "KILL")
    check("KILL also ends what has left the console", there and ended(hidden) == {"signal": 9} and until(lambda: not alive({left})),
          (left, there, get(hidden)))

    # Attached from a console, which here is another session's.
    outer = run(path + "\\battle.exe", "attach", cmd, options=("--cols", "80", "--rows", "24"))
    check("attach shows the session", shows(outer, r">$"), screen(outer))
    tarae("type", outer, "echo 붙어서 친 글\r")
    check("what is typed there arrives", shows(cmd, "^붙어서 친 글$") and shows(outer, "^붙어서 친 글$"),
          (screen(cmd), screen(outer)))
    tarae("keys", outer, "ctrl-]")
    check("ctrl-] leaves it", ended(outer) is not None and get(cmd)["exit"] is None, (get(outer), screen(outer)))

    before, old = (screen(cmd), screen(power), screen(many)), daemon()
    type_line(cmd, "ping -n 4 127.0.0.1 & echo while nobody looked")
    windows(SYSTEM + "taskkill.exe", "/F", "/PID", str(old["pid"]))
    check("the daemon is killed", until(lambda: not alive({old["pid"]})), old)
    time.sleep(4)
    now = (screen(cmd), screen(power), screen(many))
    check("a new daemon finds the sessions", daemon()["pid"] != old["pid"] and get(cmd)["exit"] is None)
    check("the screens are as they were", now[1:] == before[1:], (before[1:], now[1:]))
    check("what was printed meanwhile is there", shows(cmd, "^while nobody looked"), now[0])
    check("an ended session keeps its exit", get(many)["exit"] == {"code": 0}, get(many))
    type_line(cmd, "echo 다시")
    check("and they take input", shows(cmd, "^다시$"), screen(cmd))

    tarae("daemon", "stop")
    check("a stopped daemon leaves the sessions too", get(cmd)["exit"] is None and screen(power) == before[1])

    _, rights, _ = windows(SYSTEM + "icacls.exe", HOME)
    entries = re.findall(r"(\S+):((?:\(\w+(?:,\w+)*\))+)", rights)
    check("only this user and the system may open the home", len(entries) == 2 and "SYSTEM" in rights, rights)
    me = windows(SYSTEM + "whoami.exe")[1].strip()
    windows(SYSTEM + "icacls.exe", HOME + "\\daemon.sock", "/deny", me + ":(W)")
    check("who may not write to the socket's file can't connect", tarae("ls")[0] == 64)
    windows(SYSTEM + "icacls.exe", HOME + "\\daemon.sock", "/remove:d", me)
    check("and this one may again", tarae("ls")[0] == 0)
    # What lower.exe starts has no console, so only its exit says something. A daemon that was started over ssh has the rights of a usual one.
    usual = lambda *argv: windows("./b/lower.exe", EXE.replace("/", "\\"), *argv)[0]
    check("a usual program may ask the daemon that ssh started", usual("ls") == 0)
    # In the foreground it keeps those of an administrator, whom ssh logs in as.
    tarae("daemon", "stop")
    high = subprocess.Popen([EXE, "daemon"], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    check("one of an administrator runs in its place", until(lambda: high.poll() is None and tarae("ls")[0] == 0) and high.poll() is None, high.poll())
    check("it refuses the same user's usual programs", usual("ls") == 64 and usual("daemon", "stop") != 0 and high.poll() is None)
    tarae("daemon", "stop")
    check("and ends when an administrator says so", until(lambda: high.poll() is not None))
    check("the sessions are there as before", until(lambda: screen(power) == before[1]) and get(cmd)["exit"] is None)
    children()
    check("stop", clean_up()[0] == 0)
    check("no process of ours remains", until(lambda: not alive(seen), 8) and not children(), (alive(seen), children()))
finally:
    if os.path.exists(HOME):
        if children():
            clean_up()
            time.sleep(1)
        for pid in children():
            windows(SYSTEM + "taskkill.exe", "/F", "/PID", str(pid))
        shutil.rmtree(HOME, ignore_errors=True)
    for it in ("b/a script.cmd",):
        if os.path.exists(it):
            os.remove(it)
print(f"{len(failed)} failed, {time.time() - began:.0f} s")
sys.exit(1 if failed else 0)
PYTHON
