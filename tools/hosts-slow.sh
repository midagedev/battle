#!/bin/bash
# hosts-slow.sh me@desk /PATH/OF/battle [DIR]: how long things take with a real other machine: whose turn it is, a conversation, closing one and
# opening it again, past sessions, and a file into it (examples/hosts_slow.rt). It opens no real agent: `claude` is a script there, in a home of its
# own below /tmp, which is ended and removed afterwards. The battle there has to be the version of this checkout.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
to=${1:?whom?} battle=${2:?where is battle there?} far=/tmp/bslow$$ line=/tmp/bslow$$.sock
over() { /usr/bin/ssh -S "$line" -T "$to" "$@"; }
/usr/bin/ssh -M -S "$line" -o ControlPersist=600 -o BatchMode=yes -fN "$to"
away() {
  over "[ -d $far ] && { for it in $far/sessions/*/; do $far/battle kill \$(basename \$it); done; $far/battle daemon stop; sleep 1; rm -rf $far; }" > /dev/null 2>&1 || true
  /usr/bin/ssh -S "$line" -O exit "$to" 2> /dev/null || true
}
trap away EXIT
made=$(mktemp -d); mkdir -p "$made/me/bin" "$made/me/.claude/projects" "$made/me/src/press/.git" "$made/settings" "$made/records" "$made/talks" "$made/turns"
cat > "$made/battle" <<END
#!/bin/sh
export TARAE_HOME=$far BATTLE_HOME=$far/settings HOME=$far/me
exec "$battle" "\$@"
END
# As in examples/far_again.rt: it keeps a record of what is said to it, and can be gone on with.
cat > "$made/me/bin/claude" <<'END'
#!/bin/sh
cfg=$HOME/.claude; mkdir -p "$cfg/sessions"; before= id=
for word in "$@"; do [ "$before" = --resume ] && id=$word; before=$word; done
[ -n "$id" ] || id=$(uuidgen | tr A-Z a-z)
file=$cfg/sessions/$$.json
printf '{"pid":%s,"sessionId":"%s","cwd":"%s","startedAt":%s}' $$ "$id" "$PWD" "$(date +%s)000" > "$file"
trap 'rm -f "$file"; exit 129' HUP
echo "ready $*"
while read -r line; do
  at=$cfg/projects/$(pwd -P | LC_ALL=C sed 's/[^A-Za-z0-9]/-/g'); mkdir -p "$at"
  printf '{"type":"user","message":{"role":"user","content":"%s"},"uuid":"%s","timestamp":"%s"}\n' "$line" "$(uuidgen)" "$(date -u +%Y-%m-%dT%H:%M:%S.000Z)" >> "$at/$id.jsonl"
  echo "did $line"
done
END
# As in the part `facts` of examples/hosts.rt: does what a file says, and its hook after it.
cat > "$made/turns/claude" <<END
#!/bin/sh
say() { printf '\033]7501;state=%s\007' "\$1"; }
say idle; echo ready
while :; do if mv $far/do-1 $far/now-1 2>/dev/null; then read -r state event < $far/now-1; say \$state; sed 1d $far/now-1 | $far/battle hook \$event; fi; sleep 0.02; done
END
printf '#!/bin/sh\necho a program; exec cat\n' > "$made/talks/claude"
for it in .zprofile .bash_profile .profile; do echo 'PATH="$HOME/bin:/usr/bin:/bin"; export PATH' > "$made/me/$it"; done
echo 'ref: refs/heads/main' > "$made/me/src/press/.git/HEAD"
chmod 755 "$made/battle" "$made/me/bin/claude" "$made/turns/claude" "$made/talks/claude"
# A record like that of a day's work: 60 turns, 5 MB, most of it what commands said.
python3 -I - "$made/records/talk.jsonl" <<'END'
import json, sys
out = open(sys.argv[1], 'w')
def put(n, kind, message, **more): out.write(json.dumps({"type": kind, "timestamp": f"2026-12-24T{1 + n // 60:02}:{n % 60:02}:00.000Z", **more, "message": message}) + "\n")
def turn(n, asks, says):
    put(2 * n, "user", {"content": asks}, promptSource="typed")
    put(2 * n, "assistant", {"id": f"a{n}", "content": [{"type": "tool_use", "id": f"t{n}", "name": "Bash", "input": {"command": "make", "description": "Try it"}}], "usage": {"output_tokens": 900}})
    put(2 * n, "user", {"content": [{"type": "tool_result", "tool_use_id": f"t{n}", "content": "\n".join(f"line {it} of turn {n} said {it * 7919 % 10007}" for it in range(2400))}]})
    put(2 * n + 1, "assistant", {"id": f"b{n}", "content": [{"type": "text", "text": says}], "usage": {"output_tokens": 300}})
for n in range(60): turn(n, f"Earlier request {n}", f"Earlier answer {n}. One file changed, and the tests pass.")
turn(60, "Make the labels fit", "## The labels fit\n\nThe limit was in `labels.toml`.")
END
over "mkdir -m 700 $far"
tar cf - -C "$made" . | gzip | over "tar xzf - -C $far"
rm -rf "$made"
for it in turns/claude talks/claude; do
  over "echo '{\"program\":null,\"argv\":[\"$far/$it\"],\"cwd\":\"$far/me/src/press\",\"label\":\"$it\"}' | $far/battle far start" | tail -1
done
over "ls -l $far/records/talk.jsonl | awk '{print \$5 \" bytes of a record\"}'; echo '{\"conversation\":\"talk\",\"transcript\":\"$far/records/talk.jsonl\",\"is_over\":true,\"since\":1,\"turns\":1,\"said\":\"\",\"task\":\"\"}' > $far/sessions/2/battle.json"
TO=$to PROGRAM=$far/battle FAR=$far CONTROL=$line BATTLE_HAS_TURN=1 SECONDS_MAX=${SECONDS_MAX:-240} bash "$here/tools/drive.sh" hosts_slow ${3:+"$3"}
