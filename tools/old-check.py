#!/usr/bin/python3 -I
"""old-check.py [--new FILE] [--keep] [--window] [--far] VERSION...: whether sessions that a published battle has opened go on under this one.

    tools/build.sh && python3 -I tools/old-check.py 0.4.0 0.5.1 0.6.0

Sessions live for days and battle comes out every few of them, so the agents that run are from an older one as a rule: with its keeper, its hooks
and its daemon. Each VERSION is the file that people have, from the release on GitHub, kept in ~/.cache/battle-old. It opens sessions with a
stand-in for `claude`; then the app's file is replaced, as a person does it, and FILE (out/battle) does all the rest:

    before    the old one alone. What fails here is no matter of this check
    beside    the new program and its hooks, with the daemon of the old one still there
    after     the new daemon. It knows nothing of what the old one had only in its head, and has to act like that
    under     the old one in its place again, as somebody might do whom the new one doesn't suit, with the daemon of the new one still there
    back      the old daemon
    again     and the new one once more, which must not believe what it had written down before

Everything has folders of its own in /tmp, and no window opens. What only a window shows is in examples/old.rt and examples/takeover.rt, which
--window runs as well: there the app itself puts its daemon in the place of the old one. With --far the two are on two machines, one here and one
there, and then the other way round: tools/old/far.py.
KNOWN is what is known not to go, with its reason in `docs/WHY.md`. It is no failure, and `ok` once it goes. There is none now."""
import argparse, hashlib, json, os, pathlib, re, shutil, signal, socket, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'old'))
sys.dont_write_bytecode = True
import far
CACHE = pathlib.Path(os.environ.get('BATTLE_OLD') or pathlib.Path.home() / '.cache/battle-old')
RELEASES = 'https://github.com/midagedev/battle/releases/download'
TEAM = 'XEF9KH7N43'


def published(version):
    """The app of that version. It is taken only with the signature that all of them have."""
    folder = CACHE / version / 'app'
    if not (folder / 'battle.app').is_dir():
        got = pathlib.Path(tempfile.mkdtemp(prefix='get-', dir=(CACHE.mkdir(parents=True, exist_ok=True), CACHE)[1]))
        name = f'battle-{version}-arm64.zip'
        for it in (name, name + '.sha256'): subprocess.run(['/usr/bin/curl', '-fsSL', '--proto', '=https', '-o', str(got / it), f'{RELEASES}/v{version}/{it}'], check=True)
        if hashlib.sha256((got / name).read_bytes()).hexdigest() != (got / (name + '.sha256')).read_text().split()[0]: sys.exit(f'{name} is not what its .sha256 says')
        subprocess.run(['/usr/bin/ditto', '-x', '-k', str(got / name), str(got / 'app')], check=True)
        folder.parent.mkdir(exist_ok=True)
        (got / 'app').rename(folder)
        shutil.rmtree(got)
    subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict', f'-R=anchor apple generic and certificate leaf[subject.OU] = "{TEAM}"', str(folder / 'battle.app')], check=True)
    return folder / 'battle.app'


# An agent that says nothing of its state, with a helper that stays below it, as the servers of MCP do. It writes so many lines first.
MUTE = r"""#!/usr/bin/perl
$| = 1;
exec 'sleep', '9999' unless fork;
system 'stty raw -echo';
select undef, undef, undef, .3;
print "\e[?2004h", (map { "mute line $_ of many\r\n" } 1 .. $ARGV[0]), "ready\r\n> ";
print $key while sysread STDIN, $key, 99;
"""


class Check:
    def __init__(self, version, new):
        self.version, self.phase, self.bad, self.known_bad = version, 'before', [], 0
        self.top = pathlib.Path(tempfile.mkdtemp(prefix='bo-', dir='/tmp')).resolve()
        self.home, self.tarae, self.app = self.top / 'home', self.top / 't', self.top / 'Applications/battle.app'
        self.old, self.new, self.known = published(version), new, {}
        for it in (self.home / 'bin', self.top / 'tmp', self.app.parent): it.mkdir(parents=True)
        shutil.copy(HERE / 'old/claude.py', self.home / 'bin/claude')
        (self.home / 'bin/mute').write_text(MUTE)
        (self.home / 'bin/mute').chmod(0o755)
        for it in ('.profile', '.zprofile', '.bash_profile'): (self.home / it).write_text('PATH="$HOME/bin:/usr/bin:/bin"; export PATH\n')
        self.env = {'HOME': str(self.home), 'CFFIXED_USER_HOME': str(self.home), 'USER': os.environ.get('USER', 'nobody'), 'SHELL': '/bin/sh', 'PATH': '/usr/bin:/bin', 'LANG': 'en_US.UTF-8',
            'TMPDIR': f'{self.top}/tmp/', 'TARAE_HOME': str(self.tarae), 'BATTLE_HOME': str(self.top / 'settings'), 'BATTLE_LANGUAGE': 'en'}
        self.repo = self.home / 'src/shop'
        self.repo.mkdir(parents=True)
        for it in (['init', '-q', '-b', 'main'], ['config', 'user.name', 'a'], ['config', 'user.email', 'user@example.com'], ['commit', '-q', '--allow-empty', '-m', 'first']): self.run(['/usr/bin/git', *it], cwd=self.repo)

    # ---- What there is to do with it.

    def run(self, words, cwd=None, limit=30, **more):
        return subprocess.run([str(it) for it in words], env=self.env, cwd=cwd or self.home, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=limit, **more)

    def battle(self, *words, limit=30):
        it = self.run([self.app / 'Contents/MacOS/battle', *words], limit=limit)
        self.last = f'battle {" ".join(str(it)[:60] for it in words)}: {it.returncode} {it.stdout[-300:]!r} {it.stderr[-500:]!r}'
        return it

    def ask(self, method, **params):
        """The daemon itself, without a program of battle's between."""
        with socket.socket(socket.AF_UNIX) as line:
            line.settimeout(10)
            line.connect(str(self.tarae / 'daemon.sock'))
            line.sendall(json.dumps({'id': 1, 'method': method, 'params': params}).encode() + b'\n')
            answer = json.loads(line.makefile().readline())
        self.last = f'{method} {params}: {str(answer)[:600]}'
        return answer.get('result')

    def screen(self, session, lines=0): return (self.ask('read', session=session, history=lines) or {}).get('text', '')
    def state(self, session): return ((self.ask('get', session=session) or {}).get('status') or {}).get('state')
    def half(self, session): return self.ask('get', session=session)['status'].get('draft')
    def said(self, session):
        file = self.home / 'said' / session
        return [json.loads(it) for it in file.read_text().splitlines()] if file.exists() else []
    def told(self, session, text): return any(text in it.get('prompt', '') + it.get('context', '') for it in self.said(session))
    def letter(self, session, text):
        """The number of the letter with this text that came to a session: of a question the one to answer it by."""
        for it in self.said(session):
            came = it.get('context', '') + (it['prompt'] if it.get('by') == 'hook' else '')
            found = re.search(r'(?:question|answer) (\d+) from session [^\n]*\n' + re.escape(text), came)
            if found: return found.group(1)
    def facts(self, session):
        file = self.tarae / 'sessions' / session / 'battle.json'
        return json.loads(file.read_text()) if file.exists() else {}
    def records(self):
        file = self.tarae / 'restore/sessions.json'
        return json.loads(file.read_text()) if file.exists() else []

    def until(self, is_so, limit=8):
        end = time.monotonic() + limit
        while True:
            try: good = is_so()
            except (OSError, ValueError, KeyError): good = False
            if good or time.monotonic() > end: return good
            time.sleep(0.05)

    def check(self, what, good, limit=8, known=False):
        good = self.until(good, limit) if callable(good) else good
        if known and not good:
            self.known_bad += 1
            return print(f'KNOWN   {self.version} {self.phase:8} {what}', flush=True)
        print(f'{"ok    " if good else "FAILED"}  {self.version} {self.phase:8} {what}', flush=True)
        if not good:
            self.bad.append(f'{self.phase}: {what}')
            print(f'            {getattr(self, "last", "")}', flush=True)
        return good

    def put(self, app):
        """The way it is replaced in the Finder: another one in its place, and the old one is gone. For less than a millisecond there is none,
        and a hook that begins just then fails. That is so with every app, and not looked at here: the last turn's hooks are over first."""
        size = lambda: sum(it.stat().st_size for it in (self.home / 'said').glob('*'))
        before = -1
        while before != (before := size()): time.sleep(0.5)
        next_ = self.app.with_name('next.app')
        if app.is_dir(): subprocess.run(['/bin/cp', '-Rc', str(app), str(next_)], check=True)
        else:
            for it in ('MacOS', 'Resources'): (next_ / 'Contents' / it).mkdir(parents=True)
            shutil.copy(app, next_ / 'Contents/MacOS/battle')
            shutil.copy(app.with_name('words.bin'), next_ / 'Contents/Resources/words.bin')
            shutil.copy(self.old / 'Contents/Info.plist', next_ / 'Contents/Info.plist')
        if self.app.exists():
            self.app.rename(self.app.with_name('gone.app'))
            next_.rename(self.app)
            shutil.rmtree(self.app.with_name('gone.app'))
        else: next_.rename(self.app)

    def daemon(self): return (self.ask('daemon.info') or {}).get('version')

    # ---- What has to be so of the sessions, whichever battle asks.

    def start(self, label, *more):
        it = self.battle('start', '--cwd', self.repo, '--label', label, *more, limit=60)
        session = it.stdout.split()[0] if it.stdout.split() else ''
        self.check(f'a session starts: {label}', it.returncode == 0 and bool(session))
        if session:
            self.known[label] = session
            self.check(f'{label} is ready', lambda: 'ready' in self.screen(session) and any(line.get('hook') == 'SessionStart' for line in self.said(session)))
        return session

    def goes_on(self, label):
        """One that was there before: seen, typed to, read, made larger, with what it wrote."""
        id_, word = self.known[label], f'{self.phase} {label}'
        self.check(f'{label} is in the list', lambda: re.search(rf'^{id_}\*?  (done|idle|quiet)  name: {label} ', self.battle('who').stdout, re.M))
        sent = self.battle('send', id_, f'say {word}')
        self.check(f'{label} takes a text', sent.returncode == 0 and self.until(lambda: self.told(id_, f'say {word}')))
        self.check(f'{label} shows its answer', lambda: f'did say {word}' in self.battle('read', id_).stdout)
        self.check(f'{label} says that it is done', lambda: self.state(id_) == 'done')
        self.check(f'the hooks of {label} write down its turn', lambda: self.facts(id_).get('is_over') and self.facts(id_).get('said', '').startswith(f'did say {word}'))
        wrong = [it for it in self.said(id_) if 'hook' in it and (it['code'] or it['err'])]
        self.check(f'no hook of {label} went wrong{": " + str(wrong[-1]) if wrong else ""}', not wrong)
        size = [90 + len(self.bad) % 7 + {'before': 0, 'beside': 10, 'after': 20, 'under': 27, 'back': 34, 'again': 41}[self.phase], 31]
        self.ask('resize', session=id_, cols=size[0], rows=size[1])
        self.check(f'{label} has its new size', lambda: any(it.get('size') == size for it in self.said(id_)) and f'size {size[0]}x{size[1]}' in self.screen(id_, 100))
        self.check(f'{label} has the lines from before', lambda: all(f'line {n} 줄' in self.screen(id_, 2000) for n in (0, 399)))

    def asks(self, label):
        id_ = self.known[label]
        self.battle('send', id_, 'choose')
        def is_asked():
            it = (self.ask('get', session=id_) or {}).get('status') or {}
            return it.get('state') == 'blocked' and it.get('blocked_kind') == 'permission' and it.get('message') == 'approve Bash: 만들기'
        self.check(f'{label} asks, and it is said what', is_asked)
        return is_asked

    def answers(self, label, is_asked):
        id_ = self.known[label]
        self.check(f'the question of {label} is still said', is_asked)
        self.check(f'no text goes into the question of {label}', self.battle('send', id_, 'no').returncode != 0 and not self.told(id_, 'no'))
        self.ask('type', session=id_, text='1', person=True)
        self.check(f'{label} has its answer', lambda: any(it.get('chosen') == '1' for it in self.said(id_)) and self.state(id_) == 'done')

    def letters(self, one, two):
        first, second, word = self.known[one], self.known[two], f'{self.phase}, {one} to {two}'
        command = f'battle ask {second} --timeout 1 "{word}?"'
        self.battle('send', first, '!' + command)
        self.check(f'a letter of {one} comes to {two}', lambda: self.letter(second, f'{word}?'), 12)
        number = self.letter(second, f'{word}?')
        self.check(f'{one} is done with asking', lambda: self.state(first) == 'done', 12)
        if number: self.battle('send', second, f'!battle reply {number} "{word}!"')
        self.check(f'the answer of {two} comes to {one}', lambda: bool(number) and bool(self.letter(first, f'{word}!')), 12)

    def enters(self, *labels):
        """A person presses Enter there, and from then on it is known that nothing is half-written. The app says that for all, if it has its
        own daemon take the place of the older one."""
        for it in labels: self.ask('type', session=self.known[it], text='\r', person=True)
        self.check('an Enter says that nothing is half-written', lambda: all(self.half(self.known[it]) is False for it in labels))

    def leaves_word(self):
        """From 0.6.0 on a daemon that goes writes down for the next one what it knew."""
        return tuple(int(it) for it in self.version.split('.')) >= (0, 6, 0)

    def waits(self, label):
        """What was half-written there when the daemon went is nobody's to know, unless that one left word of it, and a letter would be sent in one with it."""
        id_, text = self.known[label], f'{self.phase} for {label}'
        if self.leaves_word(): self.check(f'what is half-written in {label} is still known', self.half(id_) is True)
        else: self.check(f'what is half-written in {label} is unknown', self.half(id_) is None)
        self.check(f'no text goes into {label}', self.battle('send', id_, text).returncode != 0 and text not in self.screen(id_))
        self.battle('send', self.known['one'], f'!battle tell {id_} "{text}"')
        time.sleep(3)
        # It has no lines of its own, and what is long is written over itself.
        letters = lambda: self.screen(id_, 200).count('[battle mail] 1 letter')
        before = letters()
        self.check('nor a letter', text not in self.screen(id_, 200) and before == (self.phase == 'again'))
        self.ask('type', session=id_, text='\r', person=True)
        self.check('it comes once the person has sent theirs', lambda: self.half(id_) is False and letters() == before + 1, 15)

    def closes(self, label, branch):
        """With its worktree, in which there is something that nobody has committed. Somebody has spoken to it: `docs/WHY.md` 284 has the others."""
        id_ = self.known[label]
        self.goes_on(label)
        folder = pathlib.Path(self.ask('get', session=id_)['cwd'])
        (folder / 'left.txt').write_text('mine')
        it = self.battle('close', id_)
        self.check(f'{label} closes', it.returncode == 0 and all(one['id'] != id_ for one in self.ask('list')))
        self.check(f'the worktree of {label} is gone, and what was in it is kept', lambda: not folder.exists() and self.run(['/usr/bin/git', 'show', f'refs/battle/left/{branch}:left.txt'], cwd=self.repo).stdout == 'mine')

    # ---- The way of one version.

    def whole(self):
        began = time.monotonic()
        self.put(self.old)
        self.start('one')
        self.start('two')
        self.start('tree', '--branch', 'side')
        self.start('tree2', '--branch', 'side2')
        self.start('asks')
        for it in ('one', 'two', 'tree', 'tree2'): self.battle('send', self.known[it], 'lines 400')
        self.goes_on('one')
        self.goes_on('two')
        self.letters('one', 'two')
        is_asked = self.asks('asks')
        for label, lines in (('mute', 10), ('mute2', 90000)):
            self.known[label] = self.battle('run', '--label', label, '--', self.home / 'bin/mute', lines).stdout.strip()
            self.check(f'{label} is at rest', lambda: 'ready' in self.screen(self.known[label]) and self.state(self.known[label]) == 'quiet')
        self.ask('type', session=self.known['mute'], text='half', person=True)
        self.check('what is half-written in mute is known', self.half(self.known['mute']))
        old_daemon = self.daemon()
        self.check(f'this is it, {self.battle("--version").stdout.strip()}', f'battle {self.version}' in self.battle('--version').stdout and old_daemon in self.battle('--version').stdout)

        self.phase = 'beside'
        self.put(self.new)
        self.check(f'the daemon is still the old one, {old_daemon}', self.daemon() == old_daemon)
        self.goes_on('one')
        self.goes_on('two')
        self.letters('one', 'two')
        self.start('young')
        self.battle('send', self.known['young'], 'lines 400')
        self.goes_on('young')
        self.letters('young', 'one')
        self.closes('tree', 'side')
        self.answers('asks', is_asked)
        is_asked = self.asks('asks')
        # More than what the program's own ring holds, so that the new daemon has it from what the old one wrote down.
        long = self.start('long')
        self.battle('send', long, 'lines 90000')
        self.check('long has written it all', lambda: self.state(long) == 'done' and 'line 89999' in self.screen(long, 50), 20)

        self.phase = 'after'
        self.battle('daemon', 'stop')
        self.battle('ls')
        self.check(f'the daemon is the new one, {self.daemon()}', lambda: self.daemon() and self.daemon() in self.battle('--version').stdout)
        self.check('all of them are there', lambda: {it['id'] for it in self.ask('list') if not it['exit']} == {self.known[it] for it in ('one', 'two', 'tree2', 'asks', 'young', 'long', 'mute', 'mute2')})
        self.check('long has its last 1900 lines', all(f'line {n} 줄' in self.screen(long, 2000) for n in (88100, 89000, 89999)))
        self.check('mute is still at rest', lambda: self.state(self.known['mute']) == 'quiet')
        self.check('mute2 is still at rest', lambda: self.state(self.known['mute2']) == 'quiet')
        self.check('its helpers are known only if the old one left word of them', self.ask('get', session=self.known['mute2'])['status']['helpers_known'] is self.leaves_word())
        self.enters('one', 'two', 'young', 'long', 'tree2')
        self.waits('mute')
        self.goes_on('one')
        self.goes_on('two')
        self.goes_on('young')
        self.letters('one', 'young')
        self.letters('young', 'two')
        self.answers('asks', is_asked)
        self.closes('tree2', 'side2')
        self.start('new')
        self.battle('send', self.known['new'], 'lines 400')
        self.goes_on('new')
        self.letters('new', 'one')

        self.phase = 'under'
        self.ask('type', session=self.known['mute'], text='half', person=True)
        self.check('what is half-written in mute is known', self.half(self.known['mute']) is True)
        new_daemon = self.daemon()
        self.put(self.old)
        self.check('the daemon is still the new one', self.daemon() == new_daemon)
        self.goes_on('one')
        self.goes_on('new')
        self.letters('new', 'two')
        # As many as may be open are.
        for it in ('mute2', 'asks'): self.battle('close', self.known[it])
        self.start('under')
        self.battle('send', self.known['under'], 'lines 400')
        self.goes_on('under')
        self.start('tree3', '--branch', 'side3')
        self.battle('send', self.known['tree3'], 'lines 400')
        self.closes('tree3', 'side3')

        self.phase = 'back'
        self.battle('daemon', 'stop')
        self.battle('ls')
        self.check('the daemon is the old one again', lambda: self.daemon() == old_daemon)
        self.check('all of them are there', lambda: {it['id'] for it in self.ask('list') if not it['exit']} == {self.known[it] for it in ('one', 'two', 'young', 'long', 'mute', 'new', 'under')})
        for it in ('one', 'young', 'new', 'under'): self.goes_on(it)
        self.letters('new', 'one')

        self.phase = 'again'
        self.put(self.new)
        self.battle('daemon', 'stop')
        self.battle('ls')
        self.check('the daemon is the new one', lambda: self.daemon() == new_daemon)
        self.enters('one', 'under')
        self.waits('mute')
        for it in ('one', 'under'): self.goes_on(it)
        print(f'{self.version}: {len(self.bad)} failed, {self.known_bad} known, {time.monotonic() - began:.0f} s', flush=True)

    def end(self, keep):
        """Only what is below this check's own folder."""
        try:
            for it in self.ask('list') or []: self.ask('kill', session=it['id'])
            self.ask('daemon.stop')
        except (OSError, ValueError): pass
        held = subprocess.run(['/usr/sbin/lsof', '-t', str(self.tarae / 'daemon.lock'), *map(str, self.tarae.glob('sessions/*/k.sock'))], capture_output=True, text=True).stdout.split()
        for it in held: os.kill(int(it), signal.SIGKILL)
        if keep: print(f'kept: {self.top}')
        else: shutil.rmtree(self.top, ignore_errors=True)


def main():
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument('--new', type=pathlib.Path, default=HERE.parent / 'out/battle')
    asked.add_argument('--keep', action='store_true', help='leave the folder in /tmp')
    asked.add_argument('--window', action='store_true', help='this window beside that daemon, too: tools/drive.sh old')
    asked.add_argument('--far', action='store_true', help='the two on two machines, too')
    asked.add_argument('versions', nargs='+', metavar='VERSION')
    given = asked.parse_args()
    given.new = given.new.resolve()
    failed = {}
    for version in given.versions:
        one = Check(version, given.new)
        try: one.whole()
        finally: one.end(given.keep)
        failed[version] = one.bad
        for is_near in (True, False) if given.far else ():
            both = [Check(version, given.new), Check(version, given.new)]
            try: far.pair(*both, both[0 if is_near else 1], given.new)
            finally:
                for it in both: it.end(given.keep)
            one.bad += both[0].bad + both[1].bad
        for drive in ('old', 'takeover') if given.window else ():
            if subprocess.run(['/bin/bash', str(HERE / 'drive.sh'), drive, str(one.old)], env={**os.environ, 'SECONDS_MAX': '110'}).returncode: one.bad.append(drive)
    sys.exit(any(failed.values()))


if __name__ == '__main__': main()
