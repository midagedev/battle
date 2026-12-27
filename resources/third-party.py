#!/usr/bin/env python3
"""third-party.py RATTLE YEOUL [windows] > resources/THIRD_PARTY.txt: the notices of what is inside battle's executable.

RATTLE is a checkout of the compiler's repository at the commit that .github/compiler.sh names, with rattle/library,
rattle/third_party, rattle/NOTICE and LICENSE. YEOUL is a checkout of yeoul. Run it again when that commit changes, or when
something new goes into the executable; tools/release.sh refuses a file that was made for another commit. With `windows` it is
for battle.exe and goes to resources/windows/THIRD_PARTY.txt: RATTLE is then rattle-foundation/rattle at the commit in
tools/win/compiler.sh.

An executable has Rattle's library in it, and that library adapts or follows other work, which its NOTICE lists file by
file. Every project is taken that the NOTICE ties to a source file of a crate that is linked, though most of it is not in
the executable: which function came from where can't be told from outside. Of two licenses that one may choose from, it is the MIT one.
"""
import os
import re
import subprocess
import sys

CRATES = "core|os|access|global|alloc|heap|std"
# In NOTICE's list of small crates, without a folder of their own in the text.
NAMED = ["atomic-wait", "event-listener", "regex-syntax", "replace_with", "scopeguard"]

rattle, yeoul = sys.argv[1:3]
for_windows = sys.argv[3:] == ["windows"]
system = "the DLLs that it calls are Windows's" if for_windows else "AppKit and the other frameworks are the Mac's"
ported = ("to Windows by\nhttps://github.com/rattle-foundation/rattle" if for_windows else "to the Mac by\nhttps://github.com/punnerud/rattle-macos")
commit = subprocess.run(["git", "-C", rattle, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
inside = os.path.join(rattle, "rattle")


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as file:
        return file.read().strip("\n")


def texts(folder):
    """The license to use, and the lines about whose it is."""
    all_ = sorted(it for it in os.listdir(folder) if re.match(r"(UN)?LICEN|COPY|NOTICE|AUTHORS", it.upper()))
    mit = [it for it in all_ if "MIT" in it.upper()]
    chosen = mit or [it for it in all_ if re.match(r"(UN)?LICEN|COPYING", it.upper())] or all_
    if not chosen:
        sys.exit(f"third-party.py: no license in {folder}")
    return [read(folder, it) for it in chosen[:1] + [it for it in all_ if it.startswith(("COPYRIGHT", "AUTHORS")) and it not in chosen]]


def words(text):
    return re.sub(r"\s+", " ", text).strip()


def without_apache(text):
    """Without the terms of the Apache License where they are the same, as they are long and stand at the end."""
    body = re.compile(r"[ \t]*Apache License\s+Version 2\.0, January 2004.*?END OF TERMS AND CONDITIONS", re.S)
    same = words(body.search(apache)[0])
    # Links with and without "s" are the only difference that some have.
    return body.sub(lambda it: "[The Apache License 2.0, as at the end of this file]"
                    if words(it[0]).replace("https:", "http:") == same.replace("https:", "http:") else it[0], text)


apache = read(rattle, "LICENSE")
projects = {}
for entry in re.split(r"\n\s*\n", read(inside, "NOTICE")):
    # A list such as "in library/core/src, slice/iter.rt, ..." and a whole path both have this.
    if not re.search(rf"library/({CRATES})/src|library/heap follows|library/({CRATES})'s|in library,", entry):
        continue
    for own, name in re.findall(r"((?:library/\w+/src/)?)third_party/([A-Za-z0-9_-]+)", entry):
        if name != "PROJECT":
            projects[own + "third_party/" + name] = None
for name in NAMED:
    projects["third_party/" + name] = None
for crate in CRATES.split("|"):
    folder = f"library/{crate}/src/third_party"
    if os.path.isdir(os.path.join(inside, folder)):
        for name in os.listdir(os.path.join(inside, folder)):
            if os.path.isdir(os.path.join(inside, folder, name)):
                projects[f"{folder}/{name}"] = None

by_text = {}
for path in sorted(projects, key=lambda it: (it.split("/")[-1].lower(), it)):
    # Whole files that were ported are in the library's folder, and all others in the one above.
    folder = next((it for it in (os.path.join(inside, path), os.path.join(inside, "library", path)) if os.path.isdir(it)), None)
    if not folder:
        sys.exit(f"third-party.py: there is no {path}")
    for text in map(without_apache, texts(folder)):
        by_text.setdefault("\n".join(line.rstrip() for line in text.split("\n")), []).append(path.split("/")[-1].replace("_", "-"))

line = "=" * 80
print(f"""battle is under the MIT License (LICENSE). This file has the notices of the other work in its executable.
Made by resources/third-party.py for Rattle {commit}.

There is no other package, font, picture or framework in the app; {system} own.
The icon is drawn by resources/icon.py.

{line}
yeoul and tarae (https://github.com/midagedev/yeoul, https://github.com/midagedev/tarae)
{line}

{read(yeoul, "LICENSE")}

{line}
The Unicode Character Database, of which yeoul has tables
{line}

{read(yeoul, "LICENSE-UNICODE")}

{line}
Rattle's library and runtime (https://github.com/anthropics/rattle), as ported {ported}
{line}

{read(rattle, "NOTICE")}

They are under the Apache License 2.0, whose text is at the end of this file. battle has them compiled and unmodified.

The library adapts or follows the projects below. rattle/NOTICE in Rattle's repository says which file has what of whom.""")
for text, names in by_text.items():
    print(f"\n{line}\n{', '.join(dict.fromkeys(names))}\n{line}\n\n{text}")
print(f"\n{line}\nApache License 2.0\n{line}\n\n{apache}")
