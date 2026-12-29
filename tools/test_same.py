#!/usr/bin/env python3
"""test_same.py FOLDER       whether this Mac's processor does with the instructions of FOLDER/linked.o, such as out/build-opt,
                         what same.py thinks they do

It takes some of each shape: the same instruction with other registers and numbers in it. Each runs with random registers and
memory, and again with everything else changed but what same.py says it reads:
  - what same.py works out as a number is that number,
  - the rest is the same in both runs, so it depends on nothing that same.py doesn't know of,
  - no other register, flag or byte of memory changes.
Then it takes instructions that follow each other in the functions, LONG at a time, runs those, and works out what the terms
of same.py come to with the same numbers: so what it makes of several together, such as a comparison and what comes of it.
And it takes conditional jumps, each over one instruction, and looks whether that ran.
Not tried: other jumps, calls, the instructions of an address, and those that name x18, or v30 and v31, which the test itself
needs."""
import collections
import os
import random
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import same  # noqa: E402
import shrink as s  # noqa: E402
import test_shrink  # noqa: E402
from runs import worth  # noqa: E402

LONG, ROWS = 4, 3000
JUMPED = 0x91000421  # add x1, x1, #1
EACH, RUNS, ROOM = 8, 3, 8192  # words of a shape, runs of a word, and bytes of memory, with the addresses in the middle
STATE = struct.Struct("<33Q60Q")  # x0-x30, sp and the flags, and v0-v29

C = r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <setjmp.h>
#include <signal.h>
typedef struct { uint64_t x[33]; uint64_t v[60]; } State;
extern void run(State *in, State *out, void *code, uint64_t *saved);
extern char pieces[];
static _Alignas(16384) unsigned char memory[%d];
static sigjmp_buf back;
static void odd(int signal) { siglongjmp(back, signal == SIGILL ? 0xEE : 0xDD); }
int main(void) {
    static char stack[65536];
    stack_t other = {.ss_sp = stack, .ss_size = sizeof stack};
    struct sigaction action = {.sa_handler = odd, .sa_flags = SA_ONSTACK};
    sigaltstack(&other, 0);
    sigaction(SIGILL, &action, 0);
    sigaction(SIGBUS, &action, 0);
    sigaction(SIGSEGV, &action, 0);
    static uint64_t saved[64];
    uint32_t which;
    State in, out;
    while (fread(&which, 4, 1, stdin) == 1) {
        if (fread(&in, sizeof in, 1, stdin) != 1 || fread(memory, sizeof memory, 1, stdin) != 1) return 1;
        for (int i = 0; i < 32; i++) if (in.x[i] >> 48 == 0x7e57) in.x[i] = (uint64_t)memory + sizeof memory / 2 + (int16_t)in.x[i];
        int why = sigsetjmp(back, 1);
        if (why == 0) run(&in, &out, pieces + 32 * which, saved);
        else memset(&out, why, sizeof out);
        uint64_t base = (uint64_t)memory + sizeof memory / 2;
        fwrite(&base, 8, 1, stdout);
        fwrite(&out, sizeof out, 1, stdout);
        fwrite(memory, sizeof memory, 1, stdout);
    }
    return 0;
}
"""


def assembler(pieces):
    """`run` keeps where it puts things in v31, and x0 and x16 go through v30, as an instruction may be about any of the others."""
    lines = [".text", ".globl _run, _pieces", ".p2align 2", "_run:"]
    lines += [f"stp x{n}, x{n + 1}, [x3, #{8 * (n - 19)}]" for n in range(19, 29, 2)]
    lines += ["stp x29, x30, [x3, #80]", "mov x9, sp", "str x9, [x3, #96]"]
    lines += [f"stp d{n}, d{n + 1}, [x3, #{104 + 8 * (n - 8)}]" for n in range(8, 16, 2)]
    lines += ["str x18, [x3, #176]", "str x1, [x3, #184]", "fmov d31, x3", "mov v31.d[1], x2", "add x9, x0, #264"]
    lines += [f"ldr q{n}, [x9, #{16 * n}]" for n in range(30)]
    lines += ["ldr x9, [x0, #248]", "mov sp, x9", "ldr x9, [x0, #256]", "lsl x9, x9, #28", "msr nzcv, x9"]
    lines += [f"ldr x{n}, [x0, #{8 * n}]" for n in range(1, 31) if n not in (16, 18)]
    lines += ["ldr d30, [x0, #128]", "mov x16, v31.d[1]", "br x16", "back:"]
    lines += ["fmov d30, x0", "fmov x0, d31", "ldr x0, [x0, #184]"]
    lines += [f"str x{n}, [x0, #{8 * n}]" for n in range(1, 31) if n != 18]
    lines += ["fmov x1, d30", "str x1, [x0]", "mov x1, sp", "str x1, [x0, #248]", "mrs x1, nzcv", "lsr x1, x1, #28", "str x1, [x0, #256]"]
    lines += ["add x9, x0, #264"] + [f"str q{n}, [x9, #{16 * n}]" for n in range(30)]
    lines += ["fmov x3, d31", "ldr x9, [x3, #96]", "mov sp, x9"]
    lines += [f"ldp x{n}, x{n + 1}, [x3, #{8 * (n - 19)}]" for n in range(19, 29, 2)]
    lines += ["ldp x29, x30, [x3, #80]"] + [f"ldp d{n}, d{n + 1}, [x3, #{104 + 8 * (n - 8)}]" for n in range(8, 16, 2)] + ["ret"]
    lines += [".p2align 5", "_pieces:"]
    for words in pieces:
        lines += ["ldr x0, [x0]", "fmov x16, d30"] + [f".inst {word:#x}" for word in words] + ["b back"] + ["nop"] * (LONG + 1 - len(words))
    return "\n".join(lines) + "\n"


def shape(word, it):
    """What is the same in instructions that differ only in their registers and numbers."""
    if it[0] == same.VECTOR:
        return it[0], it[1], word & ~0x1F03FF
    if it[0] == same.ATOMIC:
        return it[0], it[1]
    if it[0] == same.MEMORY:
        return (*it[:5], len(it[5]), it[8] and it[8][1:], it[9])
    return word & ~0x1F03FF & (~0xFC00 if it[0] in (same.ADD, same.LOGIC, same.FIELD, same.WIDE) else M)


M = same.M


COUNTS = {same.ADD, same.LOGIC, same.FIELD, same.PICK, same.WIDE, same.NOTHING}  # what runs.worth knows, and what sets no address


def chosen(folder):
    made, those, rows = test_shrink.Object(f"{folder}/linked.o"), set(), set()
    start, size = made.sections[0][:2]
    for it in test_shrink.read(folder).values():
        if it.kind == s.CODE and it.symbol[0] == s.FUNCTION and len(it.contents) % 4 == 0:
            words = struct.unpack(f"<{len(it.contents) // 4}I", it.contents)
            those.update(words)
            for at in range(0, len(words) - LONG, LONG):
                row = words[at:at + LONG]
                if row not in rows and all((of := same.MEANING(word)) and of[0] in COUNTS and 18 not in names(word, of) for word in row):
                    rows.add(row)
            # The recipes, which are data, have the same names and lie behind all functions.
            if places := [a for a in made.named.get(it.name, ()) if start <= a < start + size]:
                those.update(made.words[(min(places) - start) // 4:(made.after(min(places)) - start) // 4])
    shapes, jumps = collections.defaultdict(list), set()
    for word in sorted(those):
        it = same.MEANING(word)
        if it and it[0] in (same.WHEN, same.ZERO, same.BIT) and (it[0] == same.WHEN or word & 31 != 18):
            jumps.add((word & ~(0x7FFE0 if it[0] == same.BIT else 0xFFFFE0) | 2 << 5, JUMPED))
        if it is None or it[0] >= same.JUMP or it[0] == same.NOTHING:
            continue
        if it[0] == same.VECTOR and (word >> 5 & 31 > 29 and it[1] not in ("to", "x to v") or word & 31 > 29 and it[1] not in ("from", "v to x", "v to f")
                                     or it[1] in ("v", "v to x", "v to f") and (word >> 16 & 31 > 29 or word >> 10 & 31 > 29)):
            continue
        if it[0] == same.MEMORY and it[3] and max(it[5]) > 29:
            continue
        if 18 in names(word, it) or it[0] == same.MEMORY and (not -2048 <= it[7] < 2048 or it[8] and it[8][0] == it[6]):
            continue
        try:
            thought(word, None, True)
        except same.Differs:
            continue  # data between the functions, or what it doesn't allow
        shapes[shape(word, it)].append(word)
    return ([word for some in shapes.values() for word in random.sample(some, min(EACH, len(some)))], len(shapes),
            random.sample(sorted(rows), min(ROWS, len(rows))), sorted(jumps))


def names(word, it):
    those = {word & 31, word >> 5 & 31}
    if it[0] in (same.ADD, same.LOGIC, same.PICK, same.MULTIPLY, same.TWO, same.EXTRACT, same.CARRY, same.COMPARE, same.MEMORY, same.ATOMIC):
        those |= {word >> 16 & 31, word >> 10 & 31}
    return those


def a_number():
    return random.choice((0, 1, 2, M, 1 << 63, (1 << 63) - 1, 0xFFFFFFFF, 0x80000000, 0x7FF0 << 48, 0x3FF0 << 48,
                          random.getrandbits(64), random.getrandbits(64), random.getrandbits(32), random.getrandbits(8)))


def leaves_of(t, a, found):
    """The names of what a term is made of."""
    pending, been = [a], set()
    while pending:
        a = pending.pop()
        if a in been:
            continue
        been.add(a)
        what = t.what[a]
        if what[0] in ("in", "nothing"):
            found.add(what[1])
        elif what[0] != "n":
            pending += [b for b in what[2:] if isinstance(b, int)]
    return found


def thought(word, state, is_named):
    """The side after the instruction, from numbers, or from names."""
    t, side = same.Terms(), same.Side()
    if is_named:
        side.x, side.v = [t.make(64, "in", ("x", r)) for r in range(33)], [t.make(128, "in", ("v", r)) for r in range(32)]
    else:
        side.x, side.v = [t.number(n) for n in state[:33]], [t.make(128, "in", ("v", r)) for r in range(32)]
    side.stack, side.writes, side.reads, side.count = {}, t.make(0, "nothing", "memory"), t.make(0, "nothing", ()), 0
    before = side.x[:], side.v[:]
    same.does(t, side, same.MEANING(word), side.x[31] if is_named else -1, set())
    return t, side, before


def follows(row, state, out):
    """Whether the terms after these instructions come to what the processor made. Gives how many could be worked out."""
    t, side = same.Terms(), same.Side()
    side.x, side.v = [t.make(4 if r == 32 else 64, "in", ("x", r)) for r in range(33)], []
    side.stack, side.writes, side.reads, side.count = {}, t.zero, t.zero, 0
    before, known, count = side.x[:], {}, 0
    for word in row:
        same.does(t, side, same.MEANING(word), side.x[31], set())
    for r in range(33):
        n = worth(t, side.x[r], state, known)
        if r != 18 and n is not None:
            count += side.x[r] != before[r]
            assert out[r] == n, f"{[hex(w) for w in row]}: x{r} is {out[r]:#x} and not {n:#x}: {t.what[side.x[r]]}"
    return count


def jumps_so(row, state, out):
    """Whether same.py and the processor agree on a condition. Gives whether it held."""
    it = same.MEANING(row[0])
    if it[0] == same.WHEN:
        holds = same.is_met(it[1] >> 1, state[32]) ^ (it[1] & 1)
    else:
        n = 0 if it[3] == 31 else state[it[3]]
        holds = (n >> it[2] & 1) == it[1] if it[0] == same.BIT else (n & (1 << it[2]) - 1 == 0) ^ it[1]
    assert it[-1] == 2, f"{row[0]:#x} leads elsewhere"
    assert out[1] - state[1] & M == (not holds), f"{row[0]:#x} goes the other way"
    return holds


def main(folder):
    random.seed(int(os.environ.get("SEED") or 1))
    words, count, rows, jumps = chosen(folder)
    with tempfile.TemporaryDirectory() as there:
        for name, text in (("run.s", assembler([(word,) for word in words] + rows + jumps)), ("run.c", C % ROOM)):
            with open(f"{there}/{name}", "w") as file:
                file.write(text)
        subprocess.run(["cc", "-O1", "-o", f"{there}/run", f"{there}/run.s", f"{there}/run.c"], check=True)
        sent, given = [], []
        for number, word in enumerate(words):
            it, reads = same.MEANING(word), set()
            t, side, before = thought(word, None, True)
            for a, b in zip(side.x + side.v + [side.writes], before[0] + before[1] + [None]):
                if a != b:
                    leaves_of(t, a, reads)
            for _ in range(RUNS):
                state = [a_number() for _ in range(33)] + [a_number() for _ in range(60)]
                state[32] &= 15
                state[31] = 0x7E57 << 48 | 16 * random.randrange(64)
                if it[0] in (same.MEMORY, same.ATOMIC):
                    n = word >> 5 & 31
                    if it[0] == same.MEMORY and it[8]:
                        state[it[8][0]] = random.choice((0, 1, 5, 64))
                    if n != 31 and it[2 if it[0] == same.ATOMIC else 6] is not None:
                        state[n] = 0x7E57 << 48 | 16 * random.randrange(64)
                memory = random.randbytes(ROOM) if hasattr(random, "randbytes") else os.urandom(ROOM)
                other = [s if ("x", r) in reads else a_number() for r, s in enumerate(state[:33])]
                other += [s if ("v", r // 2) in reads else a_number() for r, s in enumerate(state[33:])]
                other[32] &= 15
                other[31] = state[31]
                for one in (state, other):
                    sent.append(struct.pack("<I", number) + STATE.pack(*one) + memory)
                    given.append((word, one, memory))
        for number, row in enumerate(rows + jumps):
            for _ in range(RUNS):
                state = [a_number() for _ in range(33)] + [0] * 60
                state[32] &= 15
                state[31] = 0x7E57 << 48 | 16 * random.randrange(64)
                sent.append(struct.pack("<I", len(words) + number) + STATE.pack(*state) + bytes(ROOM))
                given.append((row, state, None))
        told = subprocess.run([f"{there}/run"], input=b"".join(sent), stdout=subprocess.PIPE, check=True).stdout
    odd = set()  # there is data between the functions
    size, results = 8 + STATE.size + ROOM, []
    assert len(told) == size * len(given)
    count_ = held = 0
    for number, (word, state, memory) in enumerate(given):
        at = number * size
        base, = struct.unpack_from("<Q", told, at)
        out, after = list(STATE.unpack_from(told, at + 8)), told[at + 8 + STATE.size:at + size]
        if out[0] == out[33] == 0xEEEEEEEEEEEEEEEE:
            odd.add(word)
            continue
        assert not out[0] == out[33] == 0xDDDDDDDDDDDDDDDD, f"{word:#x} goes elsewhere in memory: {same.MEANING(word)} {[hex(s) for s in state[:33]]}"
        state = [base + same.signed(s, 16) if s >> 48 == 0x7E57 and r < 32 else s for r, s in enumerate(state)]
        if memory is None and len(word) == 2:
            held += jumps_so(word, state, out)
        elif memory is None:
            count_ += follows(word, state, out)
        else:
            results.append((word, state, memory, base, out, after))
    known = 0
    for one, two in zip(results[::2], results[1::2]):
        word, state, memory, base, out, after = one
        t, side, before = thought(word, state, False)
        named = thought(word, state, True)
        for r in range(33):
            if r == 18:
                continue
            is_changed = named[1].x[r] != named[2][0][r]
            for run in (one, two):
                if not is_changed:
                    assert run[4][r] == run[1][r], f"{word:#x} changes x{r}"
            assert not is_changed or out[r] == two[4][r], f"{word:#x}: x{r} depends on something else"
            if (n := t.value(side.x[r])) is not None:
                known += is_changed
                assert out[r] == n, f"{word:#x}: x{r} is {out[r]:#x} and not {n:#x}"
        for r in range(30):
            its = out[33 + 2 * r:35 + 2 * r]
            if named[1].v[r] == named[2][1][r]:
                assert its == state[33 + 2 * r:35 + 2 * r], f"{word:#x} changes v{r}"
            else:
                assert its == two[4][33 + 2 * r:35 + 2 * r], f"{word:#x}: v{r} depends on something else"
                what = t.what[side.v[r]]
                if what[0] == "wide" and (n := t.value(what[2])) is not None:
                    known += 1
                    assert its == [n, 0], f"{word:#x}: v{r} is {its}"
        assert after == two[5], f"{word:#x}: what it writes depends on something else"
        expected, top = bytearray(memory), side.writes
        while t.what[top][0] == "write":
            _, (more, length), top, at, value = t.what[top]
            assert t.value(at) is not None, f"{word:#x} {same.MEANING(word)} {t.what[at]}"
            place = (t.value(at) + more & M) - base + ROOM // 2
            assert 0 <= place < ROOM
            expected[place:place + length] = after[place:place + length]
            if (n := t.value(value)) is not None:
                known += 1
                assert after[place:place + length] == n.to_bytes(16, "little")[:length], f"{word:#x} writes something else"
        if t.what[top][0] == "nothing":
            assert after == expected, f"{word:#x} writes somewhere else"
        for r in range(33):  # what a load gives
            what = t.what[side.x[r]]
            if what[0] in ("read", "grow"):
                how = what[1] if what[0] == "grow" else None
                if how:
                    what = t.what[what[2]]
                place = (t.value(what[3]) + what[1][0] & M) - base + ROOM // 2
                n = int.from_bytes(memory[place:place + what[1][1]], "little")
                if how:
                    n = same.signed(n, how[0]) & (1 << how[1]) - 1
                known += 1
                assert out[r] == n, f"{word:#x} loads something else"
    print(f"{len(words) - len(odd)} instructions of {count} shapes, {len(given)} runs: {known} results are the number that same.py says, "
          f"and nothing else changes or matters. {len(odd)} words are data")
    print(f"{len(rows)} times {LONG} instructions in a row: {count_} results are what the terms come to")
    print(f"{len(jumps)} conditional jumps, {RUNS} times each: {held} times they went where same.py says, and otherwise on")


if __name__ == "__main__":
    main(sys.argv[1])
