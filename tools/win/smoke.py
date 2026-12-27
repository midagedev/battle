"""smoke.py VERSION: whether the battle.exe of this folder works for somebody who has nothing else of battle. It runs in WSL, in the folder of the
unpacked zip. The person's home, PATH and settings are replaced by empty ones, sessions run cmd.exe, and what it started is ended."""
import json, os, subprocess, sys, time

exe = os.path.abspath("battle.exe")
win = lambda path: subprocess.run(["wslpath", "-w", path], capture_output=True, text=True, check=True).stdout.strip()
os.makedirs("a home", exist_ok=True)
home = win(os.path.abspath("a home"))
given = {"USERPROFILE": home, "LOCALAPPDATA": home + "\\Local", "APPDATA": home + "\\Roaming", "TARAE_HOME": home + "\\t", "BATTLE_HOME": home + "\\b"}
env = {**{k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "TARAE"))}, **given, "WSLENV": ":".join(given)}


def battle(*argv, limit=30):
    it = subprocess.run([exe, *argv], env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=limit)
    return it.returncode, (it.stdout + it.stderr).decode("utf-8", "replace").replace("\r\n", "\n")


def check(what, ok, seen=""):
    print(("ok      " if ok else "FAILED  ") + what + ("" if ok else f"\n{seen}"), flush=True)
    bad.append(what) if not ok else None


bad = []
code, said = battle("--version")
check("says its version", code == 0 and sys.argv[1] in said, said)
code, said = battle("run", "--label", "smoke", "--", "cmd.exe", "/d", "/k", "echo 안녕하세요")
check("a session starts", code == 0, said)
time.sleep(1.5)
code, said = battle("read", "smoke")
check("and Korean comes back from it", "안녕하세요" in said, said)
battle("daemon", "stop")
time.sleep(1)
code, said = battle("read", "smoke")
check("it outlives the daemon", "안녕하세요" in said, said)
code, said = battle("ls")
pids = [json.loads(line)["pid"] for line in said.splitlines() if line.startswith("{")]
check("the list has it alone", len(pids) == 1, said)
far = subprocess.run([exe, "far", "about"], env=env, input=b"{}", capture_output=True, timeout=30).stdout.decode("utf-8", "replace")
check("another machine is told what is here", far.startswith("BATTLE-FAR 1\n{") and json.loads(far.split("\n")[1])["battle"] == sys.argv[1], far)
battle("kill", "smoke")
battle("rm", "smoke")
battle("daemon", "stop")
time.sleep(1)
left = subprocess.run(["/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe", "-NoProfile", "-Command",
    f"@(Get-Process battle -ErrorAction SilentlyContinue | Where-Object Path -eq '{win(exe)}').Count"], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()
check("nothing of it is left running", left == "0", left)
sys.exit(1 if bad else 0)
