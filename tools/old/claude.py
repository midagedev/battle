#!/usr/bin/python3 -I
"""A stand-in for `claude`, for tools/old-check.py: it keeps the files that the real one keeps about itself, says how it is by OSC 7501, and
runs the hooks of the `--settings` that it was started with, as the real one does. What it was told and what the hooks answered is in
$HOME/said/SESSION, a JSON object on each line.

A line that begins with `!` is a command, which it runs. `choose` asks for a key as for a permission, `lines N` writes many, `quit` ends it."""
import base64, fcntl, json, os, queue, re, select, signal, struct, subprocess, sys, termios, threading, time, tty, uuid

words = sys.argv[1:]
if words[:1] in (['--version'], ['-v']):
    print('2.1.358 (Claude Code)')
    sys.exit()
if words[:1] == ['auth']: sys.exit(1)


def value(name):
    for at, word in enumerate(words):
        if word == name: return words[at + 1] if at + 1 < len(words) else None
        if word.startswith(name + '='): return word[len(name) + 1:]


home = os.environ['HOME']
config = os.environ.get('CLAUDE_CONFIG_DIR') or home + '/.claude'
session = os.environ.get('TARAE_SESSION', 'none')
resumed = value('--resume')
conversation = resumed or str(uuid.uuid4())
cwd = os.getcwd()
folder = f'{config}/projects/{re.sub("[^A-Za-z0-9]", "-", cwd)}'
transcript = f'{folder}/{conversation}.jsonl'
own = f'{config}/sessions/{os.getpid()}.json'
hooks = json.loads(value('--settings') or '{}').get('hooks', {})
os.makedirs(home + '/said', exist_ok=True)
os.makedirs(config + '/sessions', exist_ok=True)
due = queue.Queue()
ring, bell = os.pipe()


def put(text):
    data = text.encode()
    while data: data = data[os.write(1, data):]


def note(**what):
    with open(f'{home}/said/{session}', 'a') as file: file.write(json.dumps(what) + '\n')


def state(it, **more):
    put('\x1b]7501;state=' + it + ''.join(f':{key}={text}' for key, text in more.items()) + '\x07')


def hook(event, matches='', **more):
    """Runs those of an event, and gives what they want to be added to the conversation."""
    said = {'session_id': conversation, 'transcript_path': transcript, 'cwd': cwd, 'hook_event_name': event, **more}
    added = []
    for group in hooks.get(event, []):
        if group.get('matcher') and not re.search(group['matcher'], matches): continue
        for one in group['hooks']:
            run = subprocess.Popen(['/bin/sh', '-c', one['command']], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if one.get('asyncRewake'):
                threading.Thread(target=stays, args=(run, said), daemon=True).start()
                continue
            out, err = run.communicate(json.dumps(said).encode(), timeout=10)
            note(hook=event, code=run.returncode, err=err.decode(errors='replace'), program=one['command'])
            if out.strip():
                text = json.loads(out).get('hookSpecificOutput', {}).get('additionalContext')
                if text: added.append(text)
    for text in added: note(context=text, event=event)
    return added


def stays(run, said):
    _, err = run.communicate(json.dumps(said).encode())
    if run.returncode == 2:
        due.put(err.decode())
        os.write(bell, b'x')


def turn(text, by):
    state('working')
    note(prompt=text, by=by)
    hook('UserPromptSubmit', prompt=text)
    os.makedirs(folder, exist_ok=True)
    with open(transcript, 'a') as file: file.write(json.dumps({'type': 'user', 'message': {'role': 'user', 'content': text}, 'sessionId': conversation, 'uuid': str(uuid.uuid4()), 'cwd': cwd, 'timestamp': time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime())}) + '\n')
    first = text.splitlines()[0] if text else ''
    if first.startswith('!'):
        done = subprocess.run(['/bin/sh', '-c', text[1:]], stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**os.environ, 'CLAUDECODE': '1'})
        note(ran=text[1:], code=done.returncode, out=done.stdout, err=done.stderr)
    elif first == 'choose':
        state('blocked', kind='permission', msg=base64.b64encode('approve Bash: 만들기'.encode()).decode())
        put('\r\nDo you want to proceed?\r\n')
        note(chosen=os.read(0, 64).decode())
        state('working')
    elif first.startswith('lines '):
        for n in range(int(first.split()[1])): put(f'line {n} 줄 \x1b[3{n % 8}mcoloured\x1b[0m\r\n')
    elif first == 'quit':
        os.remove(own)
        sys.exit()
    hook('PostToolBatch')
    put(f'\r\ndid {first[:60]}\r\n')
    more = hook('Stop', stop_hook_active=False, last_assistant_message=f'did {first[:60]}', background_tasks=[], session_crons=[])
    if more: hook('Stop', stop_hook_active=True, last_assistant_message='read a letter', background_tasks=[], session_crons=[])
    state('done')
    put('> ')


def size(*_):
    rows, cols = struct.unpack('HHHH', fcntl.ioctl(0, termios.TIOCGWINSZ, bytes(8)))[:2]
    put(f'\r\nsize {cols}x{rows}\r\n> ')
    note(size=[cols, rows])


def gone(*_):
    if os.path.exists(own): os.remove(own)
    os._exit(129)


signal.signal(signal.SIGHUP, gone)
tty.setraw(0)
with open(own, 'w') as file: json.dump({'pid': os.getpid(), 'sessionId': conversation, 'cwd': cwd, 'startedAt': int(time.time() * 1000)}, file)
note(began=words, resumed=resumed, env={it: os.environ.get(it) for it in ('TERM_PROGRAM', 'TERM_PROGRAM_VERSION', 'TARAE_HOME', 'BATTLE_HOME', 'PATH')}, pid=os.getpid())
put('\x1b[?2004h\x1b]2;stand-in\x07')
state('idle')
put(f'ready{" again" if resumed else ""}\r\n> ')
signal.signal(signal.SIGWINCH, size)
hook('SessionStart', source='resume' if resumed else 'startup')
line = b''
while True:
    try: ready, _, _ = select.select([0, ring], [], [])
    except InterruptedError: continue
    if ring in ready:
        os.read(ring, 1)
        turn(due.get(), 'hook')
        continue
    some = os.read(0, 65536)
    if not some: gone()
    some = some.replace(b'\x1b[200~', b'').replace(b'\x1b[201~', b'')
    ends = some.endswith(b'\r')
    line += some[:-1] if ends else some
    put(some.decode(errors='ignore').replace('\r', '').replace('\n', '\r\n'))
    if ends:
        text, line = line.decode(errors='replace').replace('\r', '\n'), b''
        if text.strip(): turn(text, 'typed')
