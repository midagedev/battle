"""letters-check.py [PART...]: whether sessions on Windows write to each other. It runs in WSL, at the top of WIN_FOLDER, with homes of its own, and
ends what it started. No agent is real: tools/win/stand-in is on the PATH in front. tools/win/window-check.sh runs it for `letters`."""
import json, os, re, shutil, subprocess, sys, time

SYSTEM = "/mnt/c/Windows/System32/"
top = subprocess.run(["wslpath", "-w", os.getcwd()], capture_output=True, text=True, check=True).stdout.strip()
home = f"l{os.getpid()}"
exe = "./b/battle.exe"
for it in ("t", "b", "o", "claude", "work 하나", "second"):
    os.makedirs(f"t/{home}/{it}")
shutil.copytree("src/battle/tools/win/stand-in", "b/stand-in", dirs_exist_ok=True)
here = f"{top}\\t\\{home}"
env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "TARAE"))}
env |= {"TARAE_HOME": here + "\\t", "BATTLE_HOME": here + "\\b", "OUT": here + "\\o", "CLAUDE_CONFIG_DIR": here + "\\claude",
        # Folders that WSL makes belong to nobody that git trusts. Nothing of the person's own settings is read.
        "GIT_CONFIG_GLOBAL": here + "\\gitconfig", "GIT_CONFIG_NOSYSTEM": "1",
        "WSLENV": "TARAE_HOME:BATTLE_HOME:OUT:CLAUDE_CONFIG_DIR:GIT_CONFIG_GLOBAL:GIT_CONFIG_NOSYSTEM:PATH/l",
        "PATH": ":".join([os.path.abspath("b/stand-in"), SYSTEM[:-1], SYSTEM + "WindowsPowerShell/v1.0", "/mnt/c/Windows"])}
open(f"t/{home}/gitconfig", "w").write("[safe]\n\tdirectory = *\n")
failed = []


def check(what, ok, seen=""):
    print(("ok      " if ok else "FAILED  ") + what + ("" if ok else f"\n          saw {seen!r}"), flush=True)
    if not ok:
        failed.append(what)
    return ok


def battle(*argv, given=b"", limit=60):
    it = subprocess.run([exe, *argv], env=env, input=given, capture_output=True, timeout=limit)
    return it.returncode, it.stdout.decode("utf-8", "replace").replace("\r\n", "\n"), it.stderr.decode("utf-8", "replace").replace("\r\n", "\n")


def far(word, what=None):
    out = battle("far", word, given=json.dumps(what or {}, ensure_ascii=False).encode())[1]
    return json.loads(out.partition("\n")[2])


def until(what, seconds=15):
    """What `what` gives once that is something, or its last word."""
    end = time.time() + seconds
    while True:
        it = what()
        if it or time.time() > end:
            return it
        time.sleep(0.1)


def sessions():
    return {it["id"]: it for it in map(json.loads, filter(lambda it: it.startswith("{"), battle("ls")[1].splitlines()))}


def shell(name, *argv, cwd="second", **more):
    new = far("start", {"argv": list(argv) or ["cmd.exe", "/d", "/q"], "cwd": f"{here}\\{cwd}", "label": name} | more)
    assert "id" in new, new
    battle("wait", new["id"], "--for", "quiet", "--timeout", "10")
    return new["id"]


count = 0


def within(session, line, seconds=20, end=" & call echo ended %^errorlevel% >> "):
    """Types a command at a cmd.exe in that session, and gives the code and what it said."""
    global count
    count += 1
    path = f"t/{home}/o/{count}"
    typed = [battle("type", session, f'({line}) > "%OUT%\\{count}" 2>&1{end}"%OUT%\\{count}.end"'), battle("keys", session, "Enter")]
    done = until(lambda: os.path.exists(path + ".end") and open(path + ".end").read(), seconds)
    if not done:
        print(f"note    in session {session} nothing came of it: {typed}\n{screen(session)}\n{battle('ls')[1]}", flush=True)
    text = open(path, "rb").read().decode("utf-8", "replace").replace("\r\n", "\n") if os.path.exists(path) else "nothing"
    return int(done.split()[1]) if done else None, text


def screen(session):
    return battle("read", session)[1]


def finish():
    for it in sessions():
        battle("rm", it, "--force")
    battle("daemon", "stop")
    shutil.rmtree(f"t/{home}", ignore_errors=True)


BASH = "C:\\Program Files\\Git\\bin\\bash.exe"
TEXT = "첫 줄 'one' \"two\" $HOME `id` 100%\n둘째 줄 \\ & | > <\n"


def field(name, *more):
    """A program that takes pastes and has no hooks."""
    id = shell(name, "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", f"{top}\\b\\stand-in\\field.ps1", *more)
    until(lambda: "up" in screen(id))
    return id


def taken(id):
    path = f"t/{home}/o/field-{id}"
    return [json.loads(it[5:]).replace("\r", "\n") for it in open(path, encoding="utf-8") if it.startswith("took ")] if os.path.exists(path) else []


def mail(number):
    """The line about one letter."""
    return next((it for it in battle("mail")[1].splitlines() if it.startswith(f"{number} ")), "")


def file(name, text):
    open(f"t/{home}/o/{name}", "w", encoding="utf-8", newline="\n").write(text)


def by_paste():
    a, b, d = shell("하나"), shell("둘"), field("field")
    code, out = within(a, "battle who")
    check("a session knows itself, and the others by number and name", code == 0 and re.search(rf"^{a}\*.*하나", out, re.M) and re.search(rf"^{b} .*둘", out, re.M), out)
    file("who.sh", "x=$(sh -c 'env battle who' | cat); echo \"$x\"\n")
    code, out = within(a, f'"{BASH}" -l "%OUT%\\who.sh"')
    check("also below Git Bash, whose programs take each other's place", re.search(rf"^{a}\*", out, re.M), out)
    code, out, err = battle("who")
    check("outside of the sessions nobody is one", code == 0 and "*" not in out and "outside" in err, (out, err))
    code, out = within(a, f"set TARAE_SESSION={b}& battle who")
    check("what the environment says isn't believed", re.search(rf"^{a}\*", out, re.M), out)

    code, out = within(a, "battle tell field 안녕 & battle mail")
    until(lambda: taken(d))
    got = (taken(d) or [""])[0]
    check("a letter is pasted into a program that rests, as one piece", len(taken(d)) == 1 and got.startswith("[battle mail] 1 letter.") and f'from session {a} "하나"' in got and "\n안녕\n" in got, taken(d))
    check("and is delivered then", until(lambda: ", delivered:" in mail(1)), mail(1))
    # From what an agent's shells are.
    file("text", TEXT)
    file("heredoc.sh", f"battle tell field - <<'EOF'\n{TEXT}EOF\n")
    open(f"t/{home}/o/here.ps1", "w", encoding="utf-8-sig", newline="\r\n").write(f"$OutputEncoding = [Text.UTF8Encoding]::new()\n@'\n{TEXT}'@ | battle tell field -\n")
    for n, (how, line) in enumerate([("Git Bash", f'"{BASH}" -l "%OUT%\\heredoc.sh"'), ("PowerShell 5", 'powershell -NoProfile -ExecutionPolicy Bypass -File "%OUT%\\here.ps1"'), ("a file", 'battle tell field - < "%OUT%\\text"')], 2):
        code, out = within(a, line)
        until(lambda: len(taken(d)) >= n)
        check(f"several lines with quotes arrive as they are from {how}", len(taken(d)) == n and "\n" + TEXT in taken(d)[-1], (out, taken(d)[-1:]))

    # Only what comes from a window or from `attach` is a person's.
    person = shell("person")
    battle("type", person, "battle attach field"); battle("keys", person, "Enter")
    until(lambda: "took" in screen(person))
    battle("type", person, "half a line")
    check("what a person has begun to write is known", until(lambda: json.loads(battle("get", d)[1])["status"]["draft"]), battle("get", d)[1])
    code, out = within(a, "battle tell field later")
    check("nothing comes where a person is typing", "a person is typing there" in out and len(taken(d)) == 4, out)
    battle("keys", person, "Enter")
    check("and it comes once they have sent theirs", until(lambda: len(taken(d)) == 6 and "\nlater\n" in taken(d)[-1]), taken(d)[4:])

    # Questions.
    battle("type", a, f'battle ask 둘 "몇 시?" > "%OUT%\\asked" 2>&1'); battle("keys", a, "Enter")
    until(lambda: "question" in mail(6))
    code, out = within(b, "battle ask 하나 x")
    check("two don't wait for each other", code == 1 and "itself waiting for your answer to 6" in out, out)
    code, out = within(b, 'battle reply 6 "세 시"')
    asked = lambda: open(f"t/{home}/o/asked", encoding="utf-8", errors="replace").read()
    check("whoever asked has the answer", until(lambda: "세 시" in asked()), asked())
    code, out = within(a, "battle ask 둘 --timeout 1 x")
    check("without an answer it is 124", code == 124 and "no answer to" in out, (code, out))
    code, out = within(b, "battle reply 1 x")
    check("nobody answers what was not written to them", code == 1 and "not to you" in out, out)
    code, out = battle("tell", "field", "from outside")[:2]
    check("somebody outside can write, too", code == 0 and until(lambda: "somebody outside the sessions" in taken(d)[-1]), taken(d)[-1:])
    battle("rm", d, "--force")
    check("a letter to one that is gone is refused", within(a, "battle tell field x")[0] == 1)

    # The daemon ends and another begins, while a letter waits.
    e = field("ask", "ask")
    number = within(a, "battle tell ask waits")[1].split()[0]
    check("a program that takes no paste gets none", "doesn't take pastes" in mail(number), mail(number))
    battle("daemon", "stop")
    check("the letter is still there with the next daemon, and carried", "waiting" in mail(number) and until(lambda: re.search(r'"pid"', battle("daemon", "info")[1]) or True), mail(number))
    code, out = within(a, "battle brief")
    check("brief tells of the others", code == 0 and "둘" in out and "ask" in out, out)


def claude(name, **more):
    """The stand-in for Claude Code, started as battle starts the real one."""
    id = shell(name, argv=None, program="claude", **more)
    until(lambda: "inside of" in screen(id))
    return id


def answered(id):
    """What it was told by its hooks, and with what it was woken."""
    path = f"t/{home}/o/claude-{id}"
    return [(it.partition(" ")[0], json.loads(it.partition(" ")[2])) for it in open(path, encoding="utf-8")] if os.path.exists(path) else []


def does(id, word, wait=True):
    """Has the stand-in do that, and waits until its hooks are through."""
    before = screen(id).count(f"did {word}:")
    battle("type", id, word)
    battle("keys", id, "Enter")
    if wait:
        until(lambda: screen(id).count(f"did {word}:") > before)


def state(id):
    return sessions()[id]["status"]["state"]


def by_hooks():
    # This PC's own setting is for its own window. Whoever asks from elsewhere says what its person saw.
    open(f"t/{home}/b/settings.txt", "a").write("session.full-access = on\n")
    said = [screen(claude(it, full_access=full)) for it, full in (("full", True), ("asks", False), ("silent", None))]
    check("one that another machine opens has full access only if that says so", ["skip-permissions" in it for it in said] == [True, False, False], said)
    os.remove(f"t/{home}/b/settings.txt")
    for it in sessions():
        battle("rm", it, "--force")
    a, c = shell("하나"), claude("둘")
    out = within(a, "battle tell 둘 처음")[1]
    check("before it has come up it is given nothing", "hasn't come up" in out, out)
    does(c, "start")
    check("at rest a letter begins a turn there", until(lambda: answered(c)) and answered(c)[0][0] == "woken" and "\n처음\n" in answered(c)[0][1], answered(c))
    check("and is delivered, and it works", until(lambda: ", delivered:" in mail(1)) and state(c) == "working", (mail(1), state(c)))

    out = within(a, "battle tell 둘 사이")[1]
    check("while it works a letter waits", "it is working" in out and len(answered(c)) == 1, out)
    does(c, "belowtools")
    check("an agent within the conversation isn't told", len(answered(c)) == 1, answered(c))
    does(c, "tools")
    check("it comes between two steps", answered(c)[-1][0] == "PostToolBatch" and "\n사이\n" in answered(c)[-1][1] and ", delivered:" in mail(2), answered(c)[-1:])

    does(c, "permission")
    out = within(a, "battle tell 둘 끝")[1]
    check("nothing comes to a question", "at a question for its person (permission)" in out, out)
    time.sleep(2)
    check("and the question stays", state(c) == "blocked" and len(answered(c)) == 2, (state(c), answered(c)))
    does(c, "ran")
    does(c, "stop")
    check("at the end of a turn it goes on with the letter", answered(c)[-1][0] == "Stop" and "\n끝\n" in answered(c)[-1][1] and state(c) == "working", (answered(c)[-1:], state(c)))
    does(c, "stop")
    check("without one the turn is over", state(c) == "done" and len(answered(c)) == 3, (state(c), answered(c)))

    # Another daemon, and a mailbox that somebody has written nonsense into.
    does(c, "prompt")
    within(a, "battle tell 둘 한번")
    open(f"t/{home}/t/mail/new/999", "w").write("{nonsense")
    battle("daemon", "stop")
    battle("ls")
    does(c, "stop")
    time.sleep(2)
    does(c, "stop")
    does(c, "tools")
    time.sleep(2)
    check("with another daemon and a broken file beside it a letter comes, and once", sum("\n한번\n" in it for _, it in answered(c)) == 1, answered(c)[3:])
    does(c, "stop")
    long = "가나다라 " * 1500
    file("long", long)
    within(a, 'battle tell 둘 - < "%OUT%\\long"')
    check("a long letter is begun, and says where the rest is", until(lambda: "가나다라" in answered(c)[-1][1]) and "battle mail" in answered(c)[-1][1] and len(answered(c)[-1][1]) < 9_100, answered(c)[-1][1][-300:])
    does(c, "stop")
    waits = lambda: [it for it in subprocess.run([SYSTEM + "tasklist.exe", "/v", "/fo", "csv", "/fi", "imagename eq battle.exe"], capture_output=True).stdout.splitlines() if it.strip()]
    before = len(waits())
    battle("rm", c, "--force")
    check("the one that waits goes with its session", until(lambda: len(waits()) < before) and until(lambda: not os.path.exists(f"t/{home}/t/sessions/{c}")), (before, len(waits())))


GIT = "/mnt/c/Program Files/Git/cmd/git.exe"


def git(folder, *words):
    it = subprocess.run([GIT, "-C", f"{here}\\{folder}", "-c", "user.name=a", "-c", "user.email=a@b.c", "-c", "commit.gpgsign=false", *words], env=env, capture_output=True, stdin=subprocess.DEVNULL)
    return it.stdout.decode("utf-8", "replace").strip() or it.stderr.decode("utf-8", "replace").strip()


def started(id, *words, cwd=None):
    """`battle start` from within a session: the new one's number, or 0, and all it said."""
    code, out = within(id, "battle start " + " ".join(words), 60)
    first = out.split("\n")[0].strip()
    return (first if code == 0 and first.isdigit() else 0), out


def starting():
    a = shell("하나")
    repo, base = f"{here}\\저장소", f"t/{home}"
    os.makedirs(f"{base}/저장소")
    git("저장소", "init", "-q", "-b", "main", ".")
    open(f"{base}/저장소/a.txt", "w").write("1\n")
    open(f"{base}/저장소/.gitignore", "w").write("node_modules/\n.env\n")
    open(f"{base}/저장소/.worktreeinclude", "w").write(".env\n")
    open(f"{base}/저장소/.env", "w").write("KEY=1\n")
    git("저장소", "add", "."); git("저장소", "commit", "-qm", "one")
    # A hook of the repository's is a program that nobody has asked for.
    open(f"{base}/저장소/.git/hooks/post-checkout", "w", newline="\n").write("#!/bin/sh\necho ran > ../hook-ran\necho ran > hook-ran\n")

    c, out = started(a, f'--cwd "{repo}" --label 일꾼', '"첫 일"')
    check("a session starts with a first letter", c and sessions()[c]["label"] == "일꾼" and sessions()[c]["cwd"].endswith("저장소"), out)
    if not c:
        return
    until(lambda: "inside of" in screen(c))
    text = screen(c)
    check("as Claude Code with battle's hooks, and without full access that nobody gave", "hooks: there" in text and "--name=" in text and "skip-permissions" not in text, text)
    does(c, "start")
    check("it gets the letter once it is up", until(lambda: answered(c)) and "\n첫 일\n" in answered(c)[0][1], answered(c))
    does(c, "stop")
    # The one that gave it hears of its end, and it isn't typed into a prompt of cmd.
    check("whoever gave it can read of the end", until(lambda: "일꾼: done" in battle("mail")[1]), battle("mail")[1])
    out = within(a, "battle brief")[1]
    check("and is told so once", "since you last heard" in out and "Done." in out and "since you last heard" not in within(a, "battle brief")[1], out)
    b = shell("둘")
    check("another can't close it", within(b, f"battle close {c}")[0] == 1 and c in sessions())
    code, out = within(b, f"battle watch {c}")
    check("but it can watch it", code == 0 and "next ends a turn" in out, out)
    does(c, "prompt"); does(c, "permission")
    # Only after a minute, as its person may be about to answer.
    check("and hears that it is stuck, and on what", until(lambda: "blocked" in battle("mail")[1] and "npm test" in battle("mail")[1], 80), battle("mail")[1])
    code, out = within(a, f"battle close {c}")
    check("the one that started it closes it", code == 0 and c not in sessions(), out)

    d, out = started(a, f'--cwd "{repo}" --branch fix/하나 -- cmd.exe /d /q')
    path = f"{base}/저장소-fix-하나"
    check("a session gets a branch and a folder of its own", d and os.path.isdir(path) and sessions()[d]["cwd"].endswith("저장소-fix-하나") and git("저장소-fix-하나", "branch", "--show-current") == "fix/하나", out)
    check("with the ignored files that the repository names, and without its hooks", os.path.exists(path + "/.env") and not os.path.exists(path + "/hook-ran") and not os.path.exists(base + "/hook-ran"), os.listdir(path) if os.path.isdir(path) else None)
    out = within(a, "battle brief")[1]
    check("brief knows the branch", "fix/하나" in out, out)
    same, out = started(a, f'--cwd "{repo}" --branch fix/하나 -- cmd.exe /d /q')
    check("the same branch isn't given twice", not same and "in use" in out or "다른 worktree" in out, out)
    open(path + "/new.txt", "w").write("x")
    code, out = within(a, f"battle close {d}", 60)
    check("with something that isn't committed the folder stays, and it says so", code == 0 and "worktree was kept" in out and "new.txt" in out and os.path.exists(path + "/new.txt") and d not in sessions(), out)

    e, out = started(a, f'--cwd "{repo}" --branch two -- cmd.exe /d /q')
    path = f"{base}/저장소-two"
    deep = path + "/node_modules" + "/a-long-name-of-a-package-here" * 9
    os.makedirs(deep); open(deep + "/x.js", "w").write("1")
    os.remove(path + "/.env")
    code, out = within(a, f"battle close {e}", 60)
    check("without anything to lose it goes, however long its paths are", code == 0 and "kept" not in out and not os.path.exists(path) and "two" not in git("저장소", "branch"), out)
    f, out = started(a, f'--cwd "{repo}" --branch three -- cmd.exe /d /q')
    path = f"{base}/저장소-three"
    os.remove(path + "/.env")
    other = shell("거기", cwd="저장소-three")
    code, out = within(a, f"battle close {f}", 60)
    check("where another one works it stays", code == 0 and "거기" in out and os.path.exists(path + "/a.txt"), out)
    battle("rm", other, "--force")
    none, out = started(a, f'--cwd "{here}\\second" --branch x -- cmd.exe /d /q')
    check("without a repository there is no branch, and it says why", not none and ("git repository" in out or "git 저장소" in out), out)

    # Seven more are too many.
    for n in range(20):
        new, out = started(a, "-- cmd.exe /d /q")
        if not new:
            break
    check("no session opens more than so many", not new and len(sessions()) == 8, (len(sessions()), out))


def leading():
    code, out, err = battle("meta")
    lead = out.strip()
    check("battle meta starts the lead", code == 0 and lead in sessions() and sessions()[lead]["label"] == "Lead", (out, err))
    check("and says its number the next time", battle("meta")[1].strip() == lead and len(sessions()) == 1)
    until(lambda: "inside of" in screen(lead))
    check("what it is there for goes by a file", "--append-system-prompt-file=" in screen(lead).replace("\n", "") and "You are the lead" not in screen(lead), screen(lead))
    does(lead, "start")

    def ran(command):
        before = sum(it[0] == "ran" for it in answered(lead))
        does(lead, "run " + command, wait=False)
        until(lambda: sum(it[0] == "ran" for it in answered(lead)) > before, 40)
        return [it[1] for it in answered(lead) if it[0] == "ran"][-1].replace("\r\n", "\n")

    does(lead, "prompt")
    check("with what its person asks it hears again to hand it out", any("You are battle's lead" in it[1] for it in answered(lead)), answered(lead))
    out = ran(f'battle start --cwd "{here}\\second" --label api "add the tests"')
    api = out.split("\n")[0].strip()
    check("it gives work to a new session", api in sessions(), out)
    until(lambda: "inside of" in screen(api)); does(api, "start")
    check("which gets it from the lead", until(lambda: any("add the tests" in it[1] and '"Lead"' in it[1] for it in answered(api))), answered(api))
    does(api, "prompt"); does(lead, "stop")
    had = len(answered(lead))
    does(api, "stop")
    until(lambda: "api: done" in battle("mail")[1])
    time.sleep(3)
    check("nobody wakes it, as its person hasn't said so", len(answered(lead)) == had, answered(lead)[had:])
    does(lead, "prompt")
    check("with their next words it hears that the work is done", until(lambda: any("api" in it[1] and "Done." in it[1] for it in answered(lead)[had:])), answered(lead)[had:])
    open(f"t/{home}/b/settings.txt", "a").write("lead.wake = on\n")
    does(lead, "stop")
    had = len(answered(lead))
    does(api, "prompt"); does(api, "stop")
    check("where the person has turned that on the end wakes it", until(lambda: any(it[0] == "woken" and "api" in it[1] for it in answered(lead)[had:]), 30), answered(lead)[had:])
    time.sleep(3)
    check("once", sum(it[0] == "woken" for it in answered(lead)[had:]) == 1, answered(lead)[had:])
    does(lead, "stop")
    had = len(answered(lead))
    does(lead, "clear")
    check("after its conversation was cleared it is told all of it", until(lambda: any("You are the lead session of battle." in it[1] for it in answered(lead)[had:])), answered(lead)[had:])

    # The guide's own words, in the shells that an agent has.
    guide = battle("skill")[1]
    to = shell("to", "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", f"{top}\\b\\stand-in\\field.ps1")
    until(lambda: "up" in screen(to))
    sender = shell("from")
    example = guide[guide.index("$OutputEncoding"):guide.index("\nThe same with ask")].replace("SESSION", to)
    file("skill.ps1", "\ufeff" + example.replace("the text\n", TEXT))
    within(sender, 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%OUT%\\skill.ps1"', 40)
    check("what the skill says of PowerShell sends a text as it is", until(lambda: any(TEXT.strip() in it for it in taken(to))), taken(to))
    file("skill.sh", f"battle tell {to} - <<'EOF'\nbash {TEXT}EOF\n")
    within(sender, f'"{BASH}" -l "%OUT%\\skill.sh"', 40)
    check("and of Git Bash", until(lambda: any("bash " + TEXT.strip() in it for it in taken(to))), taken(to))


class Mac:
    """What the battle of another machine says and hears by `battle far post`, as src/hosts/post.rt of the Mac does."""

    def __init__(self):
        self.ties, self.last, self.at = {}, 0, 1

    def said(self, word, **more):
        self.at += 1
        return far(word, {"from": {"id": "ab" * 8, "name": "studio", "calls": "desk", "at": self.at}} | more)

    def open(self, key, **more):
        new = self.said("open", key=key, by="7", name="리드", **more)
        if "id" in new:
            self.ties[key] = new
        return new

    def post(self, wait=0, ties=None, **more):
        all = [{"key": key, "id": it["id"], "pid": it["pid"], "by": "7", "name": "리드", "lost": False} for key, it in self.ties.items()]
        return self.said("post", wait=wait, ties=all if ties is None else ties, **more)

    def letter(self, key, text, kind="letter", about=0):
        self.last += 1
        return {"number": self.last, "key": key, "kind": kind, "about": about, "written": int(time.time() * 1000), "mood": "", "text": text}


def reached():
    about = far("about")
    check("a machine is told from any other", re.fullmatch("[0-9a-f]{16}", about["id"]) and far("about")["id"] == about["id"], about)
    mac, one, two, three = Mac(), "1" * 16, "2" * 16, "3" * 16
    os.makedirs(f"t/{home}/저장소")
    git("저장소", "init", "-q", "-b", "main", ".")
    open(f"t/{home}/저장소/a.txt", "w").write("1\n")
    git("저장소", "add", "."); git("저장소", "commit", "-qm", "one")
    wish = {"program": "claude", "argv": ["--name=일꾼"], "cwd": f"{here}\\저장소", "label": "일꾼", "branch": "fix/하나"}
    new = mac.open(one, **wish)
    check("a session opens for one of another machine, in a branch of its own", new.get("id") and new["pid"] and new["cwd"].endswith("저장소-fix-하나") and new["account"] is None, new)
    if "id" not in new:
        return
    c = new["id"]
    check("asked again it is the same one", mac.open(one, **wish) == new and len(sessions()) == 1, sessions())
    until(lambda: "inside of" in screen(c))
    first = mac.letter(one, "첫 일 'one' \"two\"\n둘째 줄")
    said = mac.post(letters=[first])
    check("its letter is taken", said["took"] == [1] and [it["id"] for it in said["sessions"]] == [c], said)
    does(c, "start")
    check("and is given to the agent, from the lead by the name of its machine", until(lambda: answered(c)) and "\n첫 일 'one' \"two\"\n둘째 줄\n" in answered(c)[0][1] and "studio/7" in answered(c)[0][1], answered(c))
    ends = until(lambda: mac.post()["ends"]) or [{}]
    check("the other side hears that it was delivered", ends[0].get("number") == 1 and ends[0].get("state") == "delivered", ends)
    said = mac.post(letters=[first], heard=[{"number": it["own"], "stamp": it["stamp"]} for it in ends])
    battle("daemon", "stop"); battle("ls")
    again = mac.post(letters=[first])
    does(c, "tools")
    check("sent twice more, also to another daemon, it comes once", said["took"] == again["took"] == [1] and not again["ends"] and sum("첫 일" in it for _, it in answered(c)) == 1, (said, again, answered(c)))

    # A call that listens is back as soon as there is something.
    helper = shell("도움")
    listens = subprocess.Popen([exe, "far", "post"], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    mac.at += 1
    began = time.time()
    listens.stdin.write(json.dumps({"from": {"id": "ab" * 8, "name": "studio", "calls": "desk", "at": mac.at}, "wait": 40, "ties": [{"key": one, "id": c, "pid": new["pid"], "by": "7", "name": "리드"}]}).encode())
    listens.stdin.close()
    time.sleep(1.5)
    # The stand-in runs it as Claude Code would, so it is from that session.
    file("report", "다 했어요")
    does(c, 'run battle tell studio/7 - < "%OUT%\\report"', False)
    heard = json.loads(listens.stdout.read().decode().partition("\n")[2])
    letters = heard["letters"]
    check("what it writes is there at once", letters and letters[0]["text"].strip() == "다 했어요" and letters[0]["key"] == one and time.time() - began < 15, (heard, screen(c)))
    check("and is offered until the other side has it", [it["number"] for it in mac.post()["letters"]] == [letters[0]["number"]] if letters else False)
    said = mac.post(took=[it["number"] for it in letters])
    check("and then no more", not said["letters"], said)
    code, out = within(helper, 'battle tell studio/7 "몰래"')
    check("another session here can't write there", code != 0 and not mac.post()["letters"], out)
    said = mac.post(letters=[mac.letter("9" * 16, "아무나"), mac.letter(one, "앞으로의 것", kind="dance")])
    check("a letter without a tie goes nowhere, and a kind that nobody knows is refused in words", 2 in said["took"] and [it["number"] for it in said["refused"]] == [3] and "아무나" not in battle("mail")[1], said)

    does(c, "stop")
    done = lambda: [it for it in mac.post()["letters"] if it["kind"] == "note"]
    check("whoever has written a report isn't told of the end of that turn, too", not until(done, 8))
    does(c, "prompt"); does(c, "stop")
    notes = until(done, 30)
    check("the end of its turn is told to the machine that gave the work", notes and "일꾼" in notes[0]["text"] and notes[0]["key"] == one, notes)
    mac.post(took=[it["number"] for it in notes or []])

    known = far("brief", {"ids": [c, "77"]})
    check("brief says what the hooks know, and where it works", list(known) == [c] and "fix/하나" in known[c]["folder"] and known[c]["conversation"] == "" and known[c]["transcript"] == "", known)

    # Its branch, by git's own fetch from a clone, through the pipe that ssh would be.
    work = f"t/{home}/저장소-fix-하나"
    open(work + "/b.bin", "wb").write(os.urandom(3_000_000))
    git("저장소-fix-하나", "add", "."); git("저장소-fix-하나", "commit", "-qm", "둘")
    open(work + "/left.txt", "w").write("x\n")
    where = far("branch", {"id": c})
    head = git("저장소-fix-하나", "rev-parse", "HEAD")
    check("the branch is known, and what isn't committed", where.get("branch") == "fix/하나" and where.get("head") == head and where.get("changed") == 1 and len(where.get("roots", [])) == 1, where)
    clone = f"t/{home}/clone"
    subprocess.run(["/usr/bin/git", "init", "-q", clone], check=True)
    began = time.time()
    it = subprocess.run(["/usr/bin/git", "-C", clone, "-c", "protocol.ext.allow=always", "-c", "fetch.fsckObjects=true", "fetch", "--quiet", "--no-tags", f"ext::{os.path.abspath(exe)} far pack {c}", "+refs/heads/fix/하나:refs/remotes/desk/fix/하나"],
                        env=env, capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
    came = subprocess.run(["/usr/bin/git", "-C", clone, "rev-parse", "refs/remotes/desk/fix/하나"], capture_output=True, text=True).stdout.strip()
    whole = subprocess.run(["/usr/bin/git", "-C", clone, "show", "refs/remotes/desk/fix/하나:b.bin"], capture_output=True).stdout == open(work + "/b.bin", "rb").read()
    check("and is fetched whole", it.returncode == 0 and came == head and whole, it.stderr.decode())
    print(f"note    3 MB were fetched in {time.time() - began:.1f} s")
    none = subprocess.run([exe, "far", "pack", "77"], env=env, capture_output=True, stdin=subprocess.DEVNULL)
    check("without such a session it says so, and nothing of git's", none.returncode == 1 and not none.stdout and b"no session 77" in none.stderr, (none.stdout, none.stderr))

    # Only what this PC's person has allowed.
    said = mac.open(two, argv=["claude", "--dangerously-skip-permissions"], cwd=here + "\\second", label="세다")
    check("full access that the person here didn't choose is refused", "not started" in said.get("error", "") and len(sessions()) == 2, said)
    said = mac.open(three, program="claude", argv=["--name=x"], cwd=here + "\\second", label="x", full_access=True)
    until(lambda: "inside of" in screen(said["id"]))
    check("nor is it given when it is asked for quietly", "skip-permissions" not in screen(said["id"]), said)
    del mac.ties[three]
    # Of a start whose answer was lost: one that never came is refused from then on, and one that is there is told.
    lost = "4" * 16
    ties = [{"key": lost, "id": "", "pid": 0, "by": "7", "name": "리드", "lost": True}, {"key": one, "id": "", "pid": 0, "by": "7", "name": "리드", "lost": True}]
    said = mac.post(ties=ties, others=[three])
    by = {it["key"]: it for it in said["sessions"]}
    check("a start that got lost is said to be none, with why, and one that is there is named", by[lost]["gone"] and "never got there" in by[lost]["why"] and by[one]["id"] == c and by[one]["pid"] == new["pid"] and not by[one]["gone"], said)
    check("and comes too late then", "never got there" in mac.open(lost, argv=["cmd.exe"], cwd=here).get("error", "") and len(sessions()) == 3)
    said = {it["key"] for it in mac.post(others=[three])["sessions"]}
    check("a tie that goes by another name of this machine stays", said == {one, three}, said)
    said = {it["key"] for it in mac.post()["sessions"]}
    check("and one that nobody names is over", said == {one}, said)

    battle("rm", c, "--force")
    gone = until(lambda: [it for it in mac.post()["sessions"] if it["gone"]])
    check("a session that has ended is said to be gone", gone and gone[0]["key"] == one, gone)
    said = subprocess.run([SYSTEM + "icacls.exe", f"{here}\\t\\mail"], capture_output=True).stdout.decode("cp949", "replace").partition("mail ")[2]
    check("nobody else on this PC reads the letters", said and "Users" not in said and "Everyone" not in said and "Authenticated" not in said, said)


def told(id, name):
    """What the stand-in was started with, and what came to it."""
    path = f"t/{home}/o/{name}-{id}"
    return [(it.partition(" ")[0], json.loads(it.partition(" ")[2])) for it in open(path, encoding="utf-8")] if os.path.exists(path) else []


def acts(id, word):
    before = screen(id).count(f"did {word}")
    battle("type", id, word); battle("keys", id, "Enter")
    until(lambda: screen(id).count(f"did {word}") > before)


def others():
    """Codex, agy, OpenCode and pi: what battle starts each with, and how it knows what each does."""
    about = {it["id"]: it for it in far("about")["programs"]}
    check("all that are installed are offered to other machines, before the shells", [it for it in about if about[it]["is_there"]][:5] == ["claude", "codex", "agy", "opencode", "pi"] and list(about)[-2:] == ["powershell", "cmd"], about)
    # A server that asks for a key, by the name of its variable. The value is in no file of battle's and on no command line.
    secret = "stand-in " + "0123456789"
    open(f"t/{home}/b/settings.txt", "a").write("onboarded = on\n")
    env.update(STAND_IN_KEY=secret, WSLENV=env["WSLENV"] + ":STAND_IN_KEY")
    code, out, err = battle("provider", "add", "local", "--url", "http://127.0.0.1:9/v1", "--key-env", "STAND_IN_KEY", "--model", "m1", "--model", "m2")
    check("a server is added by a command", code == 0, (out, err))
    offers = far("about")["offers"]
    check("and offered for pi and OpenCode only", set(offers) == {"pi", "opencode"} and all(any(it["name"] == "local" and it["models"] == ["m1", "m2"] and not it["lacks"] for it in own) for own in offers.values()), offers)
    own = next((it["id"] for it in offers["pi"] if it["name"] == "local"), "")

    def start(name, full=None, provider=None, words=()):
        new = far("start", {"program": name, "argv": list(words), "cwd": here + "\\work 하나", "label": f"{name} \"하나\" & 100%", "full_access": full, "provider": provider})
        if "id" not in new:
            check(f"{name} starts", False, new)
            return None, []
        until(lambda: "conversation:" in screen(new["id"]))
        return new["id"], [text for what, text in told(new["id"], name) if what == "word"]

    full = {"codex": "--dangerously-bypass-approvals-and-sandbox", "agy": "--dangerously-skip-permissions", "opencode": "--auto", "pi": None}
    for name in full:
        id, words = start(name)
        if not id:
            continue
        print(f"note    {name}: {words}")
        if name == "pi":
            check("pi: a name with quotes and signs is one word", words[:2] == ["--name", 'pi "하나" & 100%'], words)
        check(f"{name} starts, and asks as nobody said otherwise", full[name] not in words and not any("dangerously" in it for it in words), words)
        check(f"{name}: tarae hears from itself that it rests", until(lambda: sessions()[id]["status"]["source"] == "osc7501" and state(id) == "idle"), sessions()[id]["status"])
        if name in ("opencode", "pi"):
            acts(id, "start"); acts(id, "prompt")
        seen = []
        for word, want in (("working", "working"), ("permission", "blocked"), ("working", "working"), ("question", "blocked"), ("error", "error"), ("done", "done")):
            acts(id, word)
            seen.append(bool(until(lambda: state(id) == want, 5)))
            if word == "permission":
                status = sessions()[id]["status"]
                check(f"{name}: and what it asks for", status.get("blocked_kind") == "permission" and status.get("message") == "npm test", status)
        check(f"{name}: working, asking, failed and done", all(seen), seen)
        battle("rm", id, "--force")
        id, words = start(name, full=True)
        check(f"{name} with full access", full[name] is None or full[name] in words, words)
        battle("rm", id, "--force")

    # Letters go through the plugins, as with the hooks of Claude Code.
    a = shell("하나")
    for name in ("opencode", "pi"):
        id, words = start(name, provider={"provider": own, "model": "m2"})
        if not id:
            continue
        everything = json.dumps(told(id, name)) + battle("get", id)[1]
        check(f"{name} is given the server, and the key nowhere", f"battle-{own}/m2" in everything and secret not in everything, everything)
        acts(id, "start"); acts(id, "prompt")
        out = within(a, f"battle tell {id} 사이")[1]
        acts(id, "tools")
        check(f"{name}: a letter comes between two steps", any(what == "tools" and "\n사이\n" in text for what, text in told(id, name)), (out, told(id, name)[-2:]))
        acts(id, "stop"); acts(id, "done")
        battle("type", id, "wait"); battle("keys", id, "Enter")
        time.sleep(1)
        out = within(a, f"battle tell {id} 쉴때")[1]
        check(f"{name}: and at rest it is woken", until(lambda: any(what == "woken" and "\n쉴때\n" in text for what, text in told(id, name))), (out, told(id, name)[-2:]))
        battle("rm", id, "--force")

    # From within a session, and with the words of the person as they are.
    text = 'say "a b" & 50% ^ | <x> !y! 끝'
    file("ask.sh", f"battle start --label q -- codex '{text}'\n")
    code, out = within(a, f'"{BASH}" -l "%OUT%\\ask.sh"', 60)
    id = out.split("\n")[0].strip()
    until(lambda: "conversation:" in screen(id))
    words = [it for what, it in told(id, "codex") if what == "word"]
    check("battle start -- codex keeps every sign of what it is asked", code == 0 and words and words[-1] == text, (out, words))
    battle("rm", id, "--force")
    id, out = started(a, "--label p", "--provider local", "-- opencode")
    check("battle start --provider for OpenCode", id and until(lambda: f"battle-{own}/m1" in json.dumps(told(id, "opencode"))), out)
    id, out = started(a, "-- pi")
    check("a session that has to ask opens no pi, which never asks", not id and "pi" in out, out)
    code, out = within(a, "battle provider add x --model m --url http://127.0.0.1:9/v1")
    check("an agent adds no server", code != 0, out)
    check("what isn't installed or known is refused", "error" in far("start", {"program": "tongs", "cwd": here}))


def by_script():
    """What a person says or chooses goes to a program that npm installed as a script of cmd.exe. None of it may be read as a command there."""
    os.makedirs(f"t/{home}/npm & 50% (x)")
    # As npm's cmd-shim writes it, with PowerShell in the place of node.
    shim = """@ECHO off
GOTO start
:find_dp0
SET dp0=%~dp0
EXIT /b
:start
SETLOCAL
CALL :find_dp0
IF EXIST "%dp0%\\node.exe" (
  SET "_prog=%dp0%\\node.exe"
) ELSE (
  SET "_prog=powershell"
  SET PATHEXT=%PATHEXT:;.JS;=;%
)
endLocal & goto #_undefined_# 2>NUL || title %COMSPEC% & "%_prog%" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "STAND\\agent.ps1" codex %*
""".replace("STAND", top + "\\b\\stand-in").replace("\\\\", "\\")
    open(f"t/{home}/npm & 50% (x)/codex.cmd", "w", newline="\r\n").write(shim)
    out = "echo x> ran"
    words = [f"a & {out}1", f'a" & {out}2 & "', f'"&{out}3&"', f'""&{out}4&""', f'\\"&{out}5&\\"', f"a | {out}6", f"^& {out}7", f'^" & {out}8 & ^"', "%PATH% %cd% %OS% %%OS%% %1 %* %~f0", "%OS", "50%",
             "%cd:~,1%", "!OS! !cd!", "^^ ^a a^", "a\\", 'a\\\\"b', "(a) <b >c", "", " ", "%COMSPEC:~0,1%&x", f"`$({out}9)`; '", "모델/이름:2&3", "\t tab"]
    cwd = f"{here}\\work 하나"
    before = set(os.listdir(f"t/{home}/work 하나"))
    path = f"{here}\\npm & 50% (x)\\codex.cmd"
    # One at a time too: a quote that one leaves open could be closed by the next.
    for some in [words] + [[it] for it in words]:
        new = far("start", {"argv": [path, *some], "cwd": cwd, "label": "script"})
        if "id" not in new:
            check(f"a script starts with {some}", False, new)
            continue
        until(lambda: "conversation:" in screen(new["id"]))
        got = [text for what, text in told(new["id"], "codex") if what == "word"]
        check("a script of npm gets as they were: " + (repr(some[0]) if len(some) == 1 else "all of them"), got == some, (got, screen(new["id"])[-500:]))
        battle("rm", new["id"], "--force")
    for it in ("a\nb", f"a\r\n{out}10", "a\rb"):
        new = far("start", {"argv": [path, it], "cwd": cwd, "label": "script"})
        print(f"note    {it!r}: {new}")
        check(f"with a line break it isn't started, and says so: {it!r}", "error" in new, new)
        if "id" in new:
            battle("rm", new["id"], "--force")
    ran = set(os.listdir(f"t/{home}/work 하나")) - before | {it for it in os.listdir(f"t/{home}/npm & 50% (x)") if it.startswith("ran")}
    check("and nothing of it ran", not ran, ran)


PARTS = {"agents": others, "script": by_script, "paste": by_paste, "hooks": by_hooks, "start": starting, "lead": leading, "reached": reached}

if __name__ == "__main__":
    if len(sys.argv) != 2:
        # Each with sessions and letters of its own.
        sys.exit(max([subprocess.run([sys.executable, "-I", __file__, it], stdin=subprocess.DEVNULL).returncode for it in sys.argv[1:] or PARTS]))
    try:
        PARTS[sys.argv[1]]()
    finally:
        finish()
    sys.exit(1 if failed else 0)
