#!/usr/bin/env python3
"""Moves sessions of Claude Code from Orca to battle, one at a time. docs/FROM-ORCA.md says how to use it.

  tools/from-orca.py list            what is open in Orca, and whether it can go now. Changes nothing
  tools/from-orca.py move HANDLE     closes that terminal in Orca, waits for its end, and goes on with it in battle
  tools/from-orca.py me [--name N]   for the session that runs this: goes on in battle once the person has left it here

It reads no login and no conversation. A conversation is never open in both: battle gets it only after its program has
ended, and if that takes too long nothing is started. --full passes on that the session runs without asking.
"""
import json, os, re, subprocess, sys, time

HOME = os.path.expanduser("~")
PLACE = os.environ.get("BATTLE_HOME") or HOME + "/Library/Application Support/battle"
BATTLE = os.environ.get("BATTLE") or next((p for p in (f"{HOME}/Applications/battle.app/Contents/MacOS/battle",
    "/Applications/battle.app/Contents/MacOS/battle") if os.path.exists(p)), "battle")
FULL = "--dangerously-skip-permissions"
ORCA = ("ORCA_", "CLAUDE_CONFIG_DIR", "CLAUDECODE", "CLAUDE_CODE_", "CLAUDE_PID", "TARAE_SESSION")


def out(*words):
    return subprocess.run(words, capture_output=True, text=True).stdout


def alive(pid):
    try: os.kill(int(pid), 0)
    except ProcessLookupError: return False
    except PermissionError: pass
    return True


def accounts():
    names = {HOME + "/.claude": "-"}
    try:
        for line in open(PLACE + "/accounts.txt"):
            name, _, folder = line.rstrip("\n").partition("\t")
            names[folder] = name
    except FileNotFoundError: pass
    return names


def session(pid, folder):
    """What Claude Code itself says of a process, or None."""
    try: it = json.load(open(f"{folder}/sessions/{pid}.json"))
    except (OSError, ValueError): return None
    argv = out("ps", "-ww", "-o", "command=", "-p", str(pid))
    return dict(pid=int(pid), id=it["sessionId"], cwd=it["cwd"], status=str(it.get("status")), name=str(it.get("name") or ""),
        account=accounts().get(folder), full=FULL in argv or "bypassPermissions" in argv)


def in_orca():
    open_ = {t["handle"] for t in json.loads(out("orca", "terminal", "list", "--json"))["result"]["terminals"]}
    found = {}
    for pid in out("ps", "-axo", "pid=").split():
        # Only these two are taken from the environment, and nothing else of it is shown.
        env = out("ps", "eww", "-o", "command=", "-p", pid)
        handle = re.search(r" ORCA_TERMINAL_HANDLE=(\S+)", env)
        if not handle or handle[1] not in open_: continue
        config = re.search(r" CLAUDE_CONFIG_DIR=(.*?) [A-Za-z_][A-Za-z0-9_]*=", env)
        it = session(pid, config[1] if config else HOME + "/.claude")
        if it: found[handle[1]] = it
    return found, len(open_)


def why_not(it):
    if it["account"] is None: return "its account isn't in battle yet"
    if it["status"] != "idle": return f"it is {it['status']}"
    return ""


def short(name):
    name = " ".join(name.split())
    return name if len(name) <= 40 else name[:39] + "…"


def begin(it, name, full):
    """Starts it in battle, and says what became of it. The program has ended before."""
    words = [BATTLE, "start", "--cwd", it["cwd"], "--label", name]
    if it["account"] != "-": words += ["--account", it["account"]]
    words += ["--", "claude"] + ([FULL] if full else []) + ["--resume", it["id"]]
    env = {k: v for k, v in os.environ.items() if not k.startswith(ORCA)}
    done = subprocess.run(words, capture_output=True, text=True, env=env, cwd=HOME, stdin=subprocess.DEVNULL)
    number = done.stdout.split()[0] if done.stdout.split() else ""
    if done.returncode or not number: return f"not started: {done.stderr.strip()}\n{by_hand(it)}"
    time.sleep(4)
    all_ = [json.loads(line) for line in out(BATTLE, "ls").splitlines() if line.startswith("{")]
    runs = any(it.get("id") == number and it["status"]["state"] != "exited" for it in all_)
    return f"session {number} in battle: {name}" if runs else f"session {number} ended at once.\n{by_hand(it)}"


def by_hand(it):
    return f"The conversation is on the disk as it was. By hand: cd '{it['cwd']}' && claude --resume {it['id']}"


def ended(pid, seconds):
    until = time.time() + seconds
    while alive(pid):
        if time.time() > until: return False
        time.sleep(0.3)
    return True


def main():
    words = sys.argv[1:]
    full, name = "--full" in words, None
    words = [w for w in words if w != "--full"]
    if "--name" in words:
        at = words.index("--name")
        name = words[at + 1]
        del words[at:at + 2]
    if words == ["list"]:
        found, all_ = in_orca()
        for handle, it in sorted(found.items(), key=lambda x: x[1]["cwd"]):
            print("\t".join([handle, why_not(it) or "can go", it["account"] or "?", "full" if it["full"] else "asks", it["cwd"], short(it["name"])]))
        print(f"{len(found)} of Claude Code, {all_ - len(found)} other terminals")
    elif len(words) == 2 and words[0] == "move":
        it = in_orca()[0].get(words[1])
        if not it: sys.exit("no session of Claude Code in that terminal")
        if why_not(it): sys.exit(f"not now: {why_not(it)}")
        if words[1] == os.environ.get("ORCA_TERMINAL_HANDLE"): sys.exit("that is this session: use `me`")
        out("orca", "terminal", "close", "--terminal", words[1])
        if not ended(it["pid"], 30): sys.exit(f"it hasn't ended, so nothing was started. {by_hand(it)}")
        print(begin(it, name or short(it["name"]) or os.path.basename(it["cwd"]), full or it["full"]))
    elif words == ["me"]:
        pid, folder, it = os.getppid(), os.environ.get("CLAUDE_CONFIG_DIR") or HOME + "/.claude", None
        while pid > 1 and not it:
            it = session(pid, folder)
            if not it: pid = int(out("ps", "-o", "ppid=", "-p", str(pid)) or 0)
        if not it: sys.exit("this isn't run by Claude Code")
        if it["account"] is None: sys.exit("its account isn't in battle yet")
        name, log = name or short(it["name"]) or os.path.basename(it["cwd"]), PLACE + "/from-orca.log"
        print(f"Leave this session with /exit, and it goes on in battle as '{name}', account {it['account']}"
            f"{', without asking' if full or it['full'] else ''}. For an hour from now. What happened: {log}\n{by_hand(it)}", flush=True)
        if os.fork(): return
        os.setsid()  # Not of this terminal any more, so closing it doesn't end the wait.
        if os.fork(): os._exit(0)
        null, to = os.open(os.devnull, os.O_RDWR), os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        for at, one in ((0, null), (1, to), (2, to)): os.dup2(one, at)
        if ended(it["pid"], 3600):
            time.sleep(1)
            print(time.strftime("%H:%M:%S"), begin(it, name, full or it["full"]), flush=True)
            subprocess.run(["open", "-b", "dev.midagedev.battle"])
        else: print(time.strftime("%H:%M:%S"), "it was not left within an hour; nothing was started", flush=True)
    else: sys.exit(__doc__)


main()
