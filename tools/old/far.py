"""For tools/old-check.py --far: two machines with battles of different versions, each in a folder of its own on this Mac. In the place of `ssh`
is a script that runs over there what `ssh` would."""
import pathlib, re, subprocess


def pair(near, far, old, new):
    """`near` and `far` are Checks, of which `old` has the published version."""
    for it in (near, far):
        it.put(it.old if it is old else new)
        it.phase = 'is here' if near is old else 'is there'
    link, program, ssh = None, far.app / 'Contents/MacOS/battle', near.top / 'ssh'
    env = ' '.join(f"{name}='{value}'" for name, value in far.env.items())
    ssh.write_text(f'#!/bin/sh\n[ "$1" = -G ] && exit 1\nwhile [ "$1" != -- ]; do shift; done\nshift 2\ncd {far.home}\nexec env -i {env} /bin/sh -c "$1"\n')
    ssh.chmod(0o755)
    near.env['BATTLE_SSH'] = str(ssh)
    (near.top / 'settings').mkdir(exist_ok=True)
    (near.top / 'settings/hosts.txt').write_text(f'[desk]\nto = me@desk\nprogram = {program}\non = yes\nlead = yes\n')
    # A session doesn't have what this check has in its environment.
    asks = lambda words: near.battle('send', here, f'!BATTLE_SSH={ssh} battle {words}')
    try:
        there, here = far.start('there'), near.start('here')
        link = subprocess.Popen([str(it) for it in (near.app / 'Contents/MacOS/battle', 'link', 'desk', '--', ssh, '--', 'me@desk', f'{program} bridge')],
            env=near.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        near.check('a session there is in the list', lambda: re.search(rf'desk/{there}\b.*there', near.battle('who').stdout))
        near.check('it can be read', lambda: 'ready' in near.battle('read', f'desk/{there}').stdout)
        near.check('it is known what it does', lambda: 'there' in near.battle('brief', f'desk/{there}').stdout)
        near.battle('type', f'desk/{there}', 'x')
        near.check('it can be typed to', lambda: '> x' in far.screen(there))
        far.ask('type', session=there, text='\r')
        near.battle('--host', 'desk', 'resize', there, '101', '33')
        near.check('it takes a size', lambda: any(it.get('size') == [101, 33] for it in far.said(there)))
        asks(f'ask desk/{there} --timeout 1 "word?"')
        near.check('a letter goes there', lambda: far.letter(there, 'word?'), 15)
        far.battle('send', there, f'!battle reply {far.letter(there, "word?")} "answer!"')
        # As a letter, or still to the one that waits for it.
        near.check('its answer comes back', lambda: near.letter(here, 'answer!') or any('answer!' in it.get('out', '') for it in near.said(here)), 20)
        asks(f'start --on desk --cwd {far.repo} --label young --branch side "say hi"')
        young = lambda: next((it for it in far.ask('list') if it['label'] == 'young'), None)
        if not near.check('a session is started there, with a worktree', lambda: bool(young()), 15): return
        id_, tree = young()['id'], young()['cwd']
        near.check('it has its first letter', lambda: far.told(id_, 'say hi'), 12)
        far.run(['/usr/bin/git', 'commit', '-q', '--allow-empty', '-m', 'done'], cwd=tree)
        near.run(['/bin/rm', '-rf', near.repo])
        near.run(['/usr/bin/git', 'clone', '-q', '-b', 'main', far.repo, near.repo])
        near.check('its branch is fetched', lambda: near.battle('fetch', f'desk/{id_}', '--cwd', near.repo).returncode == 0)
        asks(f'close desk/{id_}')
        near.check('it is closed from here, with its worktree', lambda: not young() and not pathlib.Path(tree).exists(), 15)
    finally:
        if link: link.terminate(); link.wait()
