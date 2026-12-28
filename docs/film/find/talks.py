#!/usr/bin/env python3
"""talks.py: what ⌘K should find in talks.txt for each letter of the words that the film writes. The take asks the app itself, and has to say the same."""
import pathlib,sys
Q=sys.argv[1] if len(sys.argv)>1 else 'old links'
all=[]
for l in (pathlib.Path(__file__).parent/'talks.txt').read_text().splitlines():
    if l[0]=='#':all.append(([x.strip() for x in l[2:].split('|')],[]))
    else:all[-1][1].append(l[2:])
print(len(all),'conversations,',sum(1 for h,_ in all if h[3]=='0'),'run')
for n in range(2,len(Q)+1):
    w=Q[:n].lower().split()
    hit=[h[0] for h,t in all if any(all_(x) for x in t for all_ in [lambda x:__import__('builtins').all(k in x.lower() for k in w)]) or __import__('builtins').all(any(k in f.lower() for f in h[:3]) for k in w)]
    print(repr(Q[:n]),len(hit),'' if len(hit)>9 else hit)
