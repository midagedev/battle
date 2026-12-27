"""far-check.py BATTLE.exe: whether `battle far` answers as another machine asks it, by pipes and without a console. It runs in WSL, at the top of
WIN_FOLDER, with homes of its own, and ends what it started. tools/win/window-check.sh runs it for `far`; the window's side of it is in `sessions`."""
import json, os, shutil, subprocess, sys

exe = os.path.abspath(sys.argv[1])
top = subprocess.run(["wslpath", "-w", os.getcwd()], capture_output=True, text=True, check=True).stdout.strip()
home = f"f{os.getpid()}"
os.makedirs(f"t/{home}/b")
env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "TARAE"))}
env |= {"TARAE_HOME": f"{top}\\t\\{home}\\t", "BATTLE_HOME": f"{top}\\t\\{home}\\b", "SSH_CONNECTION": "1 2 3 4", "SHELL": "of-ssh", "WSLENV": "TARAE_HOME:BATTLE_HOME:SSH_CONNECTION:SHELL"}
failed = []


def check(what, ok, seen=""):
    print(("ok      " if ok else "FAILED  ") + what + ("" if ok else f"\n          saw {seen!r}"), flush=True)
    if not ok:
        failed.append(what)


def battle(*argv, given=b""):
    it = subprocess.run([exe, *argv], env=env, input=given, capture_output=True, timeout=30)
    return it.returncode, it.stdout, it.stderr


def far(word, what=None):
    code, out, err = battle("far", word, given=b"" if what is None else json.dumps(what, ensure_ascii=False).encode())
    mark, _, rest = out.partition(b"\n")
    is_plain = mark == b"BATTLE-FAR 1" and rest.endswith(b"}\n") and rest.count(b"\n") == 1 and b"\r" not in out and not err
    check(f"{word}: one line of JSON behind the mark, and the code says how it went", is_plain and code == (1 if b'{"error"' in rest else 0), (code, out, err))
    return json.loads(rest)


try:
    about = far("about")
    check("without a choice full access is null", about["system"] == "windows" and about["full_access"] is None and about["recent"] == [], about)
    check("asking about it starts no daemon", far("places", {"ids": ["1"]}) == {} and not os.path.exists(f"t/{home}/t/daemon.sock"))
    repo = f"t/{home}/내 저장소 하나"
    os.makedirs(repo + "/.git")
    open(repo + "/.git/HEAD", "w").write("ref: refs/heads/feat/가\n")
    at = f"{top}\\t\\{home}"
    said = far("folders", {"path": at.replace("\\", "/") + "/"})
    check("folders, with Korean and spaces", said["path"] == at and said["is_repo"] is False and {"name": "내 저장소 하나", "is_repo": True} in said["folders"], said)
    # A share of this PC itself, which needs no network. Only an administrator may open it.
    share = "\\\\localhost\\" + at.replace(":", "$")
    said = far("folders", {"path": share})
    print("note    a path of a share: " + ("opened" if said.get("path") == share else said.get("error", "?")))
    folder = at + "\\내 저장소 하나"
    new = far("start", {"program": None, "cwd": folder, "label": "먼 \"곳\"", "unknown": 1})
    check("a shell starts", new.get("cwd") == folder, new)
    # Quotes and what cmd.exe takes for its own go through as they are.
    more = far("start", {"argv": ["cmd.exe", "/d", "/k", "set SSH_ & set SHELL & echo end"], "cwd": folder})
    place = far("places", {"ids": [new["id"], "99"]})
    check("its place is read from git's files", {k: v for k, v in place[new["id"]].items() if k != "root"} == {"repo": "내 저장소 하나", "branch": "feat/가", "linked": False} and len(place) == 1, place)
    battle("wait", more["id"], "--for", "quiet", "--timeout", "5")
    text = battle("read", more["id"])[1].decode("utf-8", "replace")
    check("a session has nothing of ssh in its environment", "end" in text and "of-ssh" not in text and "1 2 3 4" not in text, text)
    listed = battle("ls")[1].decode()
    check("the list has both, one under its name", '먼 \\"곳\\"' in listed and listed.count('"id"') == 2, listed)
    check("the folder is the last one", far("about")["recent"][:1] == [folder])
    for word, what in [("start", {"branch": "x", "cwd": "C:\\Windows"}), ("start", {"account": "x"}), ("start", {"program": "codex"}), ("start", {"cwd": "C:\\no such"}), ("folders", {"path": "x"}), ("else", {})]:
        check(f"{word} {what} is refused in words", bool(far(word, what).get("error")))
finally:
    for line in battle("ls")[1].decode("utf-8", "replace").splitlines():
        if line.startswith("{"):
            battle("rm", json.loads(line)["id"], "--force")
    battle("daemon", "stop")
    shutil.rmtree(f"t/{home}", ignore_errors=True)
sys.exit(1 if failed else 0)
