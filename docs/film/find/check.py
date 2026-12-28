# check.py: every word that the film writes has to be in facts.md, and no made-up text may have a path, an address, or the word that this film never says.
import re,sys,pathlib
top=pathlib.Path(__file__).parent;said={r.split('|')[1].strip() for r in (top/'facts.md').read_text().splitlines() if r.startswith('|')};bad=[];n=0
for it in re.findall(r"\bw\('\w+','((?:[^'\\]|\\.)*)'",(top/'whole.js').read_text()):
    n+=1;it=re.sub(r'\s+',' ',it.replace('\\n',' ')).strip()
    if it not in said:bad.append(it)
for f in('talks.txt','pictures.py','whole.js','../../../examples/film41.rt','../../../examples/film41_turn.rt','../../../examples/film41_back.rt','week.py'):
    n+=1;m=re.search(r'/Users/|/home/|[\w.]+@[\w-]+\.\w+|Windows|PowerShell|ADHD',(top/f).read_text())
    if m:bad.append(f'{f}: {m[0]}')
print(f'{n} looked at,',f'{len(bad)} not good');print('\n'.join(bad));sys.exit(bool(bad))
