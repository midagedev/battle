#!/bin/bash
# break-check.sh: tries on the Windows machine to break battle: a damaged home, hostile requests and output, dead keepers, leaks, arguments that
# would be commands, much typed at once, and a Windows without a function. About a minute and a half. WIN_HOST, WIN_FOLDER and TARAE are as for
# tools/win/run.sh. OPT=1 tries the optimized build. It ends what it started, by number, and removes its files.
set -euo pipefail
if [ "${1:-}" != here ]; then
  # It sends the sources too.
  BUILD=1 bash "$(dirname "$0")/run.sh" examples/win/breaker.rt
  build="bash src/battle/tools/win/build.sh src/battle"
  ssh -o BatchMode=yes "$WIN_HOST" "cd '$WIN_FOLDER' && export ${OPT:+OPT=1} WIN=1 && $build/src/win/main.rt b/battle.exe ${OPT:+&& $build/examples/win/breaker.rt b/breaker.exe}"
  ssh -o BatchMode=yes "$WIN_HOST" "cd '$WIN_FOLDER' && timeout 300 bash src/battle/tools/win/break-check.sh here"
  exit
fi
exec python3 -I - << 'PYTHON'
import json, os, re, shutil, subprocess, sys, time

EXE, BREAKER, SYSTEM = "./b/battle.exe", "./b/breaker.exe", "/mnt/c/Windows/System32/"
HOME = f"t/break{os.getpid()}"
os.makedirs(HOME)
wide = lambda path: subprocess.run(["wslpath", "-w", os.path.abspath(path)], capture_output=True, text=True).stdout.strip()
env = dict(os.environ, TARAE_HOME=wide(HOME) + "\\tarae", BATTLE_HOME=wide(HOME) + "\\battle", WSLENV="TARAE_HOME:BATTLE_HOME")
env.pop("TARAE_SESSION", None)
SESSIONS = f"{HOME}/tarae/sessions"
failed, keepers = [], set()

def windows(*argv, limit=60):
    it = subprocess.run(argv, stdin=subprocess.DEVNULL, env=env, capture_output=True, timeout=limit)
    return it.returncode, (it.stdout + it.stderr).decode("utf-8", "replace").replace("\r\n", "\n")
battle = lambda *argv, **more: windows(EXE, *argv, **more)
breaker = lambda *argv, **more: windows(BREAKER, *map(str, argv), **more)

def check(what, ok, seen=""):
    print(("ok    " if ok else "FAIL  ") + what + ("" if ok else f"\n      saw: {seen!r}"[:600]), flush=True)
    if not ok:
        failed.append(what)

def last(text): return (text.strip().splitlines() or [""])[-1]
def run(*argv, size=(100, 30)):
    code, out = battle("run", "--cols", str(size[0]), "--rows", str(size[1]), "--", *argv)
    return out.strip()
def get(session):
    code, out = battle("get", session)
    return json.loads(out) if code == 0 else {}
def daemon():
    code, out = battle("daemon", "info")
    return json.loads(out)["pid"] if code == 0 else 0
def end(pid): windows(SYSTEM + "taskkill.exe", "/F", "/PID", str(pid))
def count(pid):
    """Handles, threads, and the KB that are promised and used."""
    return [int(it) for it in breaker("count", pid)[1].split()[1:]]
def settled(pid, threads=5, limit=40):
    """The same once it has let go of its callers."""
    while limit > 0 and count(pid)[1] > threads: time.sleep(0.5); limit -= 0.5
    return count(pid)
def ours():
    path = wide(EXE).replace("'", "''")
    out = windows(SYSTEM + "WindowsPowerShell/v1.0/powershell.exe", "-NoProfile", "-Command",
                  f"Get-Process battle -EA 0 | Where-Object {{ $_.Path -eq '{path}' }} | ForEach-Object {{ $_.Id }}")[1]
    return {int(it) for it in out.split() if it.isdigit()}
def ended(session, limit=20):
    while limit > 0 and (get(session).get("exit") or None) is None:
        time.sleep(0.2); limit -= 0.2
    return get(session).get("exit")

before = ours()
try:
    # A damaged home.
    one = run("cmd.exe"); time.sleep(1)
    alive = lambda: get(one).get("status", {}).get("state") == "quiet"
    def damaged(what, breaks, mends):
        end(daemon()); time.sleep(0.4)
        breaks(); check(what, alive(), battle("get", one)[1]); mends()
    big, lock, socket = f"{SESSIONS}/{2**64 - 1}", f"{HOME}/tarae/daemon.lock", f"{HOME}/tarae/daemon.sock"
    damaged("a folder with the largest number doesn't end the daemon", lambda: os.mkdir(big), lambda: os.rmdir(big))
    damaged("nor does a lock that can't be written", lambda: os.chmod(lock, 0o444), lambda: os.chmod(lock, 0o666))
    damaged("nor a folder where its socket belongs", lambda: (os.remove(socket), os.mkdir(socket)), lambda: os.path.isdir(socket) and os.rmdir(socket))
    note = open(f"{SESSIONS}/{one}/memory", "rb").read()
    end(daemon()); time.sleep(0.4)
    open(f"{SESSIONS}/{one}/memory", "wb").write(b"junk"); battle("ls")
    end(daemon()); time.sleep(0.4)
    open(f"{SESSIONS}/{one}/memory", "wb").write(note)
    check("a session that can't be opened now is there for a later daemon", alive(), battle("get", one)[1])

    # What a caller can ask.
    battle("resize", one, "65535", "65535"); time.sleep(1)
    check("a size that no console has doesn't end the session", alive(), battle("get", one)[1])
    battle("resize", one, "100", "30")
    pid = daemon()
    deep = lambda n: '{"id":' + '[' * n + '1' + ']' * n + ',"method":"daemon.info"}\n'
    lines = [deep(126), deep(127), "[" * 100000 + "\n", "\udcff\udcfe{}\n", "null\n"]
    for n in (0, -1, 65536, 2**63, 2**64 - 1, 2**64, 1.5, "x", None):
        for method, more in (("wait", {"timeout_ms": 1, "quiet_ms": n}), ("read", {"history": n}), ("wheel", {"rows": n, "col": n, "up": True}),
                             ("click", {"col": n, "row": n}), ("keys", {"keys": [n]}), ("run", {"argv": ["no"], "cols": n, "rows": n, "env": [n]})):
            lines.append(json.dumps({"id": 1, "method": method, "params": {"session": one, **more}}) + "\n")
    open(f"{HOME}/ask.txt", "w", errors="surrogateescape").write("".join(lines))
    breaker("ask", wide(f"{HOME}/ask.txt"))
    breaker("frames", one, ',"guest":true,"cols":200,"rows":60,"cell_width":65535,"cell_height":65535,"history":18446744073709551615')
    check("no request ends the daemon", daemon() == pid and alive(), battle("get", one)[1])
    settled(pid)
    open(f"{HOME}/deep.txt", "w").write(deep(126))
    held = subprocess.Popen([BREAKER, "ask", wide(f"{HOME}/deep.txt"), "3000"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, env=env)
    time.sleep(1.5)
    used = max(int(it.split()[3]) for it in breaker("stacks", pid)[1].splitlines() if it.startswith("thread"))
    held.wait()
    check("the deepest request needs half of a stack at most", 0 < used <= 512, used)

    # What is left of sessions and callers.
    breaker("frames", one, ',"cols":100,"rows":30')
    first = settled(pid)
    for n in range(4): breaker("frames", one, ',"cols":100,"rows":30,"history":100')
    settled(pid)
    several = [run("cmd.exe") for n in range(20)]
    full = count(pid)
    check("a session costs the daemon 8 MB of promised memory at most", (full[2] - first[2]) / 20 < 8192, (first, full))
    keepers |= ours() - before
    for it in several[:17]: battle("rm", it, "--force")
    for it in ours() - before - {pid}:
        if it != 0: end(it)
    for it in several[17:] + [one]: battle("rm", it, "--force")
    time.sleep(1)
    check("nothing is left of sessions, also if their keepers were ended", os.listdir(SESSIONS) == [], os.listdir(SESSIONS))
    now = settled(pid, first[1] - 1)
    check("nor in the daemon: no handle, no thread", now[0] <= first[0] + 4 and now[1] <= first[1], (first, now))

    # Arguments that would be commands.
    script = f"{HOME}/a & b % 한 글.cmd"
    open(script, "w", newline="").write(f'@echo off\r\n"{wide(BREAKER)}" argv %*\r\n')
    hostile = ['&echo NO', '"&echo NO', "%OS%", "!OS!", "^", "|more", "end\\", 'a"b c']
    it = run(wide(script), *hostile); ended(it); time.sleep(0.3)
    seen = [line for line in battle("read", it)[1].splitlines() if line.strip()]
    check("a script gets what it was given and nothing runs", seen == [f"[{word}]" for word in hostile], seen)

    # Much typed at once.
    text = "".join(f"{n}한글\r" for n in range(100))
    paste, n = [], 0
    while sum(map(len, paste)) < 1 or size < 2000 << 10:
        n += 1; line = f"{n} 붙여넣은 줄 😀 paste\n"; paste.append(line)
        size = (0 if n == 1 else size) + len(line.encode())
    wanted = (text + "\x1b[200~" + "".join(paste).replace("\n", "\r") + "\x1b[201~!").encode()
    it = run(wide(BREAKER), "keys", wide(HOME) + "\\got", str(len(wanted))); time.sleep(1)
    said = breaker("types", it, 100, 2000, 0)[1]
    got = open(f"{HOME}/got", "rb").read()
    check("2 MB typed and pasted arrive as they were", got == wanted, (len(got), len(wanted), last(said)))

    # Everything at once in a window.
    storms = [subprocess.Popen([BREAKER, "storm", str(seed), "200"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
              for seed in (int(time.time()) % 1000 * 10 + n for n in range(3))]
    ends = [(it.communicate()[0].decode("utf-8", "replace"), it.returncode) for it in storms]
    check("a window outlives any output, size, scale, key and mouse", all(code == 0 and " over" in out for out, code in ends), [last(out) for out, _ in ends])

    # As on a Windows from before 1809.
    name = b"CreatePseudoConsole"
    for exe, words in ((EXE, ("ls",)), (BREAKER, ("storm", "1", "1"))):
        old = f"{HOME}/old.exe"
        open(old, "wb").write(open(exe, "rb").read().replace(name, name[:-1] + b"X"))
        code, out = windows(old, *words)
        check(f"{os.path.basename(exe)} says that this Windows is too old", code != 0 and "1809" in out, out)
finally:
    for line in battle("ls")[1].splitlines():
        if line.startswith("{"): battle("rm", json.loads(line)["id"], "--force")
    battle("daemon", "stop"); time.sleep(0.5)
    for it in ours() - before: end(it)
    shutil.rmtree(HOME, ignore_errors=True)
print("all held" if not failed else f"{len(failed)} failed")
sys.exit(bool(failed))
PYTHON
