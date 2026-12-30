"""sessions-check.py: what tools/win/window-check.sh runs on the Windows machine for `sessions`, in WSL, at the top of WIN_FOLDER.

It runs the two parts of examples/win/check_sessions.rt, one window after the other, with a home of its own for tarae and for battle, and looks from
outside at what the parts can't see: that a killed window leaves the sessions, which programs have a console, and that nothing is left at the end.
It ends only what it started, by number."""
import os, re, shutil, subprocess, sys, threading, time

SYSTEM = "/mnt/c/Windows/System32/"
top = subprocess.run(["wslpath", "-w", os.getcwd()], capture_output=True, text=True).stdout.strip()
home = f"h{os.getpid()}"
for it in (f"t/{home}/tarae", f"t/{home}/battle", "t/work 하나", "t/work two"):
    os.makedirs(it, exist_ok=True)
shutil.rmtree("b/stand-in", ignore_errors=True)
shutil.copytree("src/battle/tools/win/stand-in", "b/stand-in")
env = dict(os.environ, TARAE_HOME=f"{top}\\t\\{home}\\tarae", BATTLE_HOME=f"{top}\\t\\{home}\\battle",
           # Not the settings of whoever works on that machine.
           CLAUDE_CONFIG_DIR=f"{top}\\t\\{home}\\claude", WSLENV="TARAE_HOME:BATTLE_HOME:CLAUDE_CONFIG_DIR:PATH/l",
           PATH=":".join([os.path.abspath("b/stand-in"), SYSTEM[:-1], SYSTEM + "WindowsPowerShell/v1.0", "/mnt/c/Windows"]))
env.pop("TARAE_SESSION", None)
failed = []
# A repository for the plus, whose worktrees go beside it. Not with the settings of whoever works on that machine.
def forget_repo():
    for it in [it for it in os.listdir("t") if it == "repo" or it.startswith("repo-")]:
        shutil.rmtree(f"t/{it}", ignore_errors=True)
forget_repo()
os.makedirs("t/repo")
for it in (["init", "-q", "-b", "main"], ["-c", "user.name=check", "-c", "user.email=user@example.com", "commit", "-q", "--allow-empty", "-m", "first"]):
    subprocess.run(["/mnt/c/Program Files/Git/cmd/git.exe", "-C", f"{top}\\t\\repo", *it], env=dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="NUL", WSLENV="GIT_CONFIG_NOSYSTEM:GIT_CONFIG_GLOBAL"), check=True)

def check(what, ok, seen=""):
    print(("ok      " if ok else "FAILED  ") + what + ("" if ok else f"\n          saw {seen!r}"), flush=True)
    if not ok:
        failed.append(what)

def windows(*argv, limit=60):
    it = subprocess.run(argv, stdin=subprocess.DEVNULL, env=env, capture_output=True, timeout=limit)
    return it.returncode, it.stdout.decode("utf-8", "replace").replace("\r\n", "\n"), it.stderr.decode("utf-8", "replace")

def programs():
    """Those of WIN_FOLDER and all below them: {number: (parent, name, whether it is ours)}. A number is given again, so a child is younger."""
    script = "Get-CimInstance Win32_Process | % { \"$($_.ProcessId) $($_.ParentProcessId) $($_.CreationDate.Ticks) $($_.Name)|$($_.ExecutablePath)\" }"
    _, out, _ = windows(SYSTEM + "WindowsPowerShell/v1.0/powershell.exe", "-NoProfile", "-Command", script)
    rows = [(int(a), int(b), int(c or 0), name, path) for a, b, c, name, path in re.findall(r"^(\d+) (\d+) (\d*) ([^|]*)\|(.*)$", out, re.M)]
    own = top.lower() + "\\b\\"
    found = {pid: (parent, name, born) for pid, parent, born, name, path in rows if path.lower().startswith(own)}
    while True:
        more = {pid: (parent, name, born) for pid, parent, born, name, _ in rows if pid not in found and parent in found and born >= found[parent][2]}
        if not more:
            return found
        found |= more

def part(which):
    """Says each line as it comes, with the seconds since the beginning of the part."""
    began, all = time.time(), []
    it = subprocess.Popen(["./b/window_check.exe", which, "b/pictures"], stdin=subprocess.DEVNULL, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    stop = threading.Timer(240, it.kill); stop.start()
    for line in it.stdout:
        line = line.decode("utf-8", "replace").rstrip()
        all.append(line)
        # What a line begins with is looked for, so the time comes last.
        print(f"{line}  [{time.time() - began:.0f} s]" if line[:2] == "ok" else line, flush=True)
    code = it.wait(); stop.cancel()
    return code, "\n".join(all)

before = programs()
try:
    code, out = part("sessions")
    check("the first window was killed, and not by an error", code == 9 and "the window is killed now" in out, code)
    check("nothing failed in it", "FAILED" not in out)
    ours = {pid: it for pid, it in programs().items() if pid not in before}
    names = sorted(it[1] for it in ours.values())
    check("the daemon, two keepers and two shells go on without a window", names.count("window_check.exe") == 3 and "cmd.exe" in names and "powershell.exe" in names, names)
    # A keeper has a console for its session, which nobody sees, and the daemon has none.
    keepers = {it[0] for it in ours.values() if it[1] in ("cmd.exe", "powershell.exe")}
    hosts = [it[0] for it in ours.values() if it[1] in ("conhost.exe", "OpenConsole.exe")]
    check("only the keepers have a console", set(hosts) <= keepers and len(hosts) == len(set(hosts)), ours)
    _, listed, _ = windows("./b/battle.exe", "ls")
    ids = re.findall(r'"id": ?"(\w+)"', listed)
    check("the command line knows both", len(ids) == 2, listed)
    texts = [windows("./b/battle.exe", "read", it)[1] for it in ids]
    check("and reads the Korean that was typed in the window", any("다시 이어짐" in it for it in texts) and any("또 5" in it for it in texts), texts)
    code, out = part("reopened")
    check("the second window found all as it was", code == 0, code)
finally:
    _, listed, _ = windows("./b/battle.exe", "ls")
    for it in re.findall(r'"id": ?"(\w+)"', listed):
        windows("./b/battle.exe", "rm", it, "--force")
    windows("./b/battle.exe", "daemon", "stop")
for _ in range(20):
    left = {pid: it for pid, it in programs().items() if pid not in before}
    if not left:
        break
    time.sleep(0.5)
check("no program and no console is left", not left, left)
for pid, it in left.items():
    if it[1] in ("window_check.exe", "battle.exe"):
        windows(SYSTEM + "taskkill.exe", "/F", "/PID", str(pid))
shutil.rmtree(f"t/{home}", ignore_errors=True)
forget_repo()
sys.exit(1 if failed else 0)
