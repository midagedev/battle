"""Runs a function as it was and as it became, with the same made-up numbers in the registers, in memory and from what it calls,
and compares what comes of both. tools/test_shrink.py does this besides asking same.py. That one follows all ways at once and
reasons about what holds on each, and this one only knows what each instruction does: a mistake in the reasoning would show here.
It isn't a proof: it sees the ways that the made-up numbers lead to.

What an instruction gives is worked out by `worth`, which test_same.py compares with the processor. Where that doesn't know the
number, as for the vector instructions, it is one made of the operation and what it is of, so it is the same for both."""
import hashlib
import struct

import same

M = same.M
STEPS = 4000  # after these the run ends, and what there is so far is compared
ELSEWHERE = 1 << 45  # where the memory is that the made-up addresses point to
STACK = 1 << 44
JUNK = 0xDEAD << 32  # what x9-x17 have after a call, other on each side, as nobody may read them


def worth(t, a, state, known):
    """The number that a term is, or None if that isn't known here. For flags it is N, Z, C and V."""
    if a in known:
        return known[a]
    name, more, *of = t.what[a]
    if name == "n":
        n = more
    elif name == "in":
        n = state[more[1]]
    else:
        of = [worth(t, b, state, known) for b in of]
        if None in of:
            n = None
        elif name in ("plus", "add"):
            n = sum(of) + (more if name == "plus" else 0) & M
        elif name == "minus":
            n = of[0] - of[1] & M
        elif name == "low":
            n = of[0] & (1 << more) - 1
        elif name in ("and", "or", "xor"):
            n = of[0] & of[1] if name == "and" else of[0] | of[1] if name == "or" else of[0] ^ of[1]
        elif name == "not":
            n = of[0] ^ (1 << more) - 1
        elif name == "shift":
            bits, kind, amount = more
            n = of[0] << amount if kind == 0 else of[0] >> amount if kind == 1 else same.signed(of[0], bits) >> amount
            n = n & (1 << bits) - 1 if kind < 3 else (of[0] >> amount | of[0] << bits - amount) & (1 << bits) - 1
        elif name == "extend":
            n = same.signed(of[0], 8 << (more & 3)) & M
        elif name == "looks":
            n = (of[0] >> more - 1 & 1) << 3 | (of[0] == 0) << 2
        elif name in ("adds", "subs"):
            n = same.flags_from(name, more, *of)
        elif name == "holds":
            n = same.is_met(more, of[0])
        elif name == "none":
            n = of[0] == 0
        elif name == "bit":
            n = of[0] >> more & 1
        elif name == "above":
            n = same.signed(of[0], more) > 0
        elif name == "is":
            n = of[0] ^ more
        elif name == "pick":
            n = of[1] if of[0] else of[2]
        elif name == "field":  # sbfm and ubfm
            bits, which, r, s = more
            n = of[0] >> r & (1 << s - r + 1) - 1 if s >= r else (of[0] & (1 << s + 1) - 1) << bits - r
            if which == 0:
                n = same.signed(n, s - r + 1 if s >= r else bits - r + s + 1) & (1 << bits) - 1
        elif name == "insert":
            bits, r, s = more
            size, to = (s - r + 1, 0) if s >= r else (s + 1, bits - r)
            taken = of[1] >> r if s >= r else of[1]
            mask = (1 << size) - 1
            n = of[0] & ~(mask << to) | (taken & mask) << to
        elif name == "part":
            n = of[0] & ~(0xFFFF << more[0]) | more[1]
        else:
            n = None
    known[a] = n if n is None else int(n)
    assert n is None or n >> t.width[a] == 0, f"{t.what[a]} is wider than {t.width[a]} bits"
    return known[a]


def made_up(*what):
    """A number that depends on these only. Many are small, or addresses, as those lead further."""
    n = int.from_bytes(hashlib.blake2b(repr(what).encode(), digest_size=16).digest(), "little")
    kind, n = n & 15, n >> 4
    if kind < 4:
        return 0
    if kind < 9:
        return n % 9
    if kind < 14:
        return ELSEWHERE + n % (1 << 30) * 8
    return n & M


class Run:
    """One of the two. `told` has what anyone else can see: writes, calls, and how it ends."""

    def __init__(self, seed, side, overflow):
        self.overflow = overflow  # the routine that ends the process as the stack is full, and looks at nothing
        self.seed, self.side, self.told, self.memory = seed, side, [], {}
        self.x = [made_up(seed, "x", r) for r in range(31)] + [STACK, 0]
        self.v = [made_up(seed, "v", r) | made_up(seed, "u", r) << 64 for r in range(32)]
        self.x[27] = STACK - (1 << 20)  # there is room on the stack
        self.calls = 0
        self.junk()

    def junk(self):
        for r in (6, *range(9, 19)):
            self.x[r] = JUNK | self.side << 8 | r
        self.x[32] = self.side * 5 + 3

    def load(self, at, size):
        n = 0
        for i in range(size):
            place = at + i & M
            if place not in self.memory:
                word = made_up(self.seed, "m", place >> 3)
                for j in range(8):
                    self.memory.setdefault((place & ~7) + j, word >> 8 * j & 255)
            n |= self.memory[place] << 8 * i
        return n

    def store(self, at, size, n):
        for i in range(size):
            self.memory[at + i & M] = n >> 8 * i & 255

    def does(self, it):
        """An instruction that goes on to the next one."""
        x, kind = self.x, it[0]

        def of(r):
            return 0 if r == 31 else x[r]

        if kind == same.MEMORY:
            _, size, load, floats, grows, those, n, more, index, how = it
            at = x[n]
            if index:
                m, option, scale = index
                value = of(m)
                if option & 3 != 3:
                    value = same.signed(value, 32) & M if option & 4 else value & 0xFFFFFFFF
                at += value << scale
            at = at + (0 if how == 1 else more) & M
            for i, r in enumerate(those):
                place = at + i * size & M
                if not load:
                    value = (self.v[r] if floats else of(r)) & (1 << 8 * size) - 1
                    self.store(place, size, value)
                    self.told.append(("write", place, size, value))
                elif floats:
                    self.v[r] = self.load(place, size)
                elif r != 31:
                    value = self.load(place, size)
                    x[r] = same.signed(value, 8 * size) & (1 << grows) - 1 if grows else value
            if how & 1:
                x[n] = x[n] + more & M
            return
        if kind == same.ATOMIC:
            _, word, n, those, into, bits = it
            self.told.append(("atomic", word, 0 if n is None else x[n], *map(of, those)))
            if into is not None and into != 31:
                x[into] = made_up(self.seed, "atomic", len(self.told)) & (1 << bits) - 1
            return
        t, side = same.Terms(), same.Side()
        side.x, side.v = [t.make(4 if r == 32 else 64, "in", ("x", r)) for r in range(33)], [t.make(128, "in", ("v", r)) for r in range(32)]
        side.stack, side.writes, side.reads, side.count = {}, t.zero, t.zero, 0
        before = side.x[:], side.v[:]
        same.does(t, side, it, -1, ())
        known = {before[1][r]: self.v[r] for r in range(32)}
        after = [(r, self.value(t, a, known)) for r, a in enumerate(side.x) if a != before[0][r]]
        others = [(r, self.value(t, a, known)) for r, a in enumerate(side.v) if a != before[1][r]]
        for r, n in after:
            x[r] = n
        for r, n in others:
            self.v[r] = n

    def value(self, t, a, known):
        n = worth(t, a, self.x, known)
        if n is None:
            name, more, *of = t.what[a]
            of = [self.value(t, b, known) for b in of]
            if name == "wide":
                n = of[0]
            elif name == "quarter":
                n = of[0] >> 32 * more & 0xFFFFFFFF
            elif name == "quarters":
                n = sum(q << 32 * i for i, q in enumerate(of))
            else:
                n = made_up(name, more, *of) & (1 << t.width[a]) - 1
            known[a] = n
        return n

    def goes(self, it):
        """Whether a condition holds."""
        if it[0] == same.WHEN:
            return same.is_met(it[1] >> 1, self.x[32]) ^ (it[1] & 1)
        n = 0 if it[3] == 31 else self.x[it[3]]
        if it[0] == same.BIT:
            return (n >> it[2] & 1) == it[1]
        return (n & (1 << it[2]) - 1 == 0) ^ it[1]

    def call(self, to, is_last=False):
        if to == self.overflow:
            self.told.append(("overflow",))
            return
        self.told.append(("call", to, *(self.x[r] for r in (*same.GIVEN, *range(19, 32 if is_last else 30))), self.x[31], *self.v))
        if is_last:
            return
        self.calls += 1
        self.junk()
        for r in range(9):
            self.x[r] = made_up(self.seed, "gives", self.calls, r)
        self.x[30] = JUNK | self.side
        self.v = [made_up(self.seed, "gives", self.calls, "v", r) for r in range(32)]

    def ends(self, how):
        x6 = self.x[6]
        self.told.append((how, x6, *(self.x[r] for r in (*same.GIVEN, *range(19, 32))), *self.v))


def follow(run, word, goes, pointed, at, is_inside):
    """Runs from `at` on. `word` gives an instruction, `goes` where a jump or call leads, as what is the same for both if that is
    elsewhere, `pointed` the same for an address, and `is_inside` whether a place is a part of the function."""
    for _ in range(STEPS):
        w = word(at)
        it = same.MEANING(w)
        same.check(it, "an instruction that isn't known")
        kind = it[0]
        if kind < same.JUMP:
            run.does(it)
            at += 4
        elif kind == same.PAGE:
            run.x[it[1]] = pointed(at)
            at += 8
        elif kind in (same.JUMP, same.CALL):
            to = goes(at, w)
            if kind == same.JUMP and not is_inside(to):
                way = run.x[30]
                if not is_inside(way) or to == run.overflow:
                    return run.call(to, True)
                run.call(to)  # at the end of a part, so it goes on where that was called from
                at = way
            elif kind == same.CALL and not is_inside(to):
                run.call(to)
                at += 4
            else:
                if kind == same.CALL:
                    run.x[30] = at + 4
                at = to
        elif kind in (same.WHEN, same.ZERO, same.BIT):
            at += it[-1] * 4 if run.goes(it) else 4
        elif kind == same.TRAP:
            run.told.append(("trap", w))
            return
        elif kind == same.HERE:
            run.x[it[1]] = at + it[2]
            at += 4
        else:
            to = run.x[it[2]]
            if it[1] == 1:
                run.call(to)
                at += 4
            elif is_inside(to):
                if it[1] == 0:  # where the table is matters to nobody
                    run.x = [0 if r == it[2] or r < 31 and n == at + 4 else n for r, n in enumerate(run.x)]
                at = to
            elif it[1] == 2:
                return run.ends("return")
            else:
                way = run.x[30]
                if not is_inside(way):
                    return run.call(to, True)
                run.call(to)
                at = way
    run.told.append(("on",))


def in_order(told):
    """What was told, with the writes between two other things from the lowest address on, but for those that touch: only the
    order of those matters."""
    out, waiting = [], []

    def settle():
        while waiting:
            first = min((it for n, it in enumerate(waiting) if all(
                other[1] >= it[1] + it[2] or it[1] >= other[1] + other[2] for other in waiting[:n])), key=lambda it: it[1])
            waiting.remove(first)
            out.append(first)

    for it in told:
        if it[0] == "write" and len(waiting) < 64:
            waiting.append(it)
            continue
        settle()
        (waiting if it[0] == "write" else out).append(it)
    settle()
    return out


def up_to(told, count):
    """All until the one of that number that is no write."""
    those = [n for n, it in enumerate(told) if it[0] != "write"]
    return told[:those[count - 1] + 1] if count else []


def differ(contents, references, made, address, leads, seed):
    """Runs both, and gives what is other after, or None. `leads` has the address now of what a reference is to."""
    words = struct.unpack("<%dI" % (len(contents) // 4), contents)
    refers = {offset: target for offset, _, target in references}
    end = made.after(address)

    def place(target):
        return leads.get(target) or made_up("nowhere", target) | 1

    old, new = (Run(seed, side, leads.get((3, same.OVERFLOW, 0))) for side in (0, 1))
    old.x[30] = new.x[30] = JUNK
    # Before, a place is one of the numbers from INSIDE on, so that none of them is an address after.
    INSIDE = 1 << 50
    follow(old, lambda at: words[(at - INSIDE) // 4], lambda at, w: place(refers[at - INSIDE]) if at - INSIDE in refers else at + 4 * same.MEANING(w)[1],
           lambda at: place(refers[at - INSIDE]), INSIDE, lambda to: INSIDE <= to < INSIDE + len(contents))
    follow(new, made.word, lambda at, w: made.goes(at, w), lambda at: made.pointed(at)[0], address,
           lambda to: address < to < end or to == address and to not in leads.values() or made.is_part(to))
    one, two = old.told, new.told
    if ("on",) in (one[-1], two[-1]):  # one of them came further in that time: up to the last call, or such, of both
        least = min(sum(it[0] not in ("write", "on") for it in those) for those in (one, two))
        one, two = up_to(one, least), up_to(two, least)
    one, two = in_order(one), in_order(two)
    # A function that gives nothing has in x6 what it looked at the stack with, or anything if it doesn't look.
    looked = STACK - (words[0] >> 10 & 0xFFF) if words[0] & 0xFFC003FF == 0xD10003E6 else None
    for a, b in zip(one, two):
        if a != b and a[0] == b[0] == "return" and a[1] == looked and a[2:] == b[2:]:
            continue
        if a != b and not (a[0] == b[0] == "return" and a[1] >> 32 == JUNK >> 32 and a[2:] == b[2:]):
            return a, b
    return None if len(one) == len(two) else (one[len(two):][:1], two[len(one):][:1])
