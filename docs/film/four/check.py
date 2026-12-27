# check.py: every word that the scenes write, and every made-up session, has to be in facts.md.
import re,sys,pathlib
top=pathlib.Path(__file__).parent;facts=(top/'facts.md').read_text();said={re.sub(r'\s+',' ',r.split('|')[1]).strip() for r in facts.splitlines() if r.startswith('|')}
said|={r.split('|')[3].strip() for r in facts.splitlines() if r.startswith('|') and r.count('|')>3};bad=[];n=0
for f in('gather.js','middle.js','more.js'):
    s=(top/f).read_text();w=re.findall(r"word\('((?:[^'\\]|\\.)*)'",s)+re.findall(r"\bw\('\w+','((?:[^'\\]|\\.)*)'",s)+re.findall(r"\['\w+','([^']*)',\d+\]",s)
    for k in re.findall(r"PR=\[(.*?)\]",s):w+=re.findall(r"'([^']*)'",k)
    for it in w:
        n+=1;it=re.sub(r'\s+',' ',it.replace('\\n',' ')).strip()
        if it not in said:bad.append(f'{f}: {it}')
r=(top.parents[2]/'examples/film4.rt').read_text();a=r[r.index('const ALL'):r.index('const MIRROR')]
# What asks later, in the acts and on Windows.
later=re.findall(r'"([^"\\]+\?)"',r[r.index('fn acts'):]+(top/'win/film4_win.rt').read_text())
for name,asks in re.findall(r'\("\w*", "\w+", "([^"]+)", "\w+", "([^"]*)"',a):later+=filter(None,(name,asks))
for it in later:
    n+=1
    if it not in said:bad.append('in a take: '+it)
# Nothing says Windows before One more thing: not the words of the first scenes, nor the texts of the made-up sessions.
for f,s in(('gather.js',(top/'gather.js').read_text()),('middle.js',(top/'middle.js').read_text()),('film4.rt',a)):
    n+=1
    if re.search(r'win-dark|win-light|Windows|PowerShell|[A-Z]:\\\\',s):bad.append(f+': gives Windows away')
print(f'{n} looked at,',f'{len(bad)} not in facts.md');print('\n'.join(bad));sys.exit(bool(bad))
