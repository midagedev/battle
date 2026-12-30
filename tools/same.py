"""Whether a function does the same as the one it was made of. tools/test_shrink.py asks it of each function of an optimized
build, and it knows nothing of how tools/shrink.py makes them: it only sees the instructions before and after.

It runs both side by side, with names in place of numbers. The registers, the flags and what lies on the stack hold terms: a
number, what a register held at the start, or an operation on other terms. Two equal terms are the same number in every run.
What anyone else can see has to be the same, in the same order:
  - each write to memory, each read but those of the function's own stack, and each atomic operation, with its address,
  - each call, with x0-x8, x19-x29, sp and the vector registers, and where it goes on after it,
  - each return, with the same registers, and x19-x30 and sp as they were at the start,
  - each condition, and both of its ways, also around loops.
What x9-x18 and the flags hold as a function begins and after a call has a name of its own on each side. So a function in which
that matters is never the same as another one, and no other register or place may be given up without this seeing it.

Where ways meet, it keeps which registers and places hold the same value, on either side, and goes over what follows until that
no longer changes: what holds at a place holds each time that a run comes there.

It takes for granted what the compiler promises, and says so here:
  - Nothing but the function itself writes to where it saved the caller's registers.
  - A plain load or store is of memory that no other thread changes at that time. Atomic ones are ldar, stlr, swp and such.
  - The address of a table of jumps is only of use for the jump into it.
  - A function that is called leaves x19-x29 and sp as they were. That is checked of each one: see `Function.leaves`.
A signal can come between any two instructions, and what it runs begins 128 bytes below sp. So nothing is written below that,
nor is x27, which has the stack's limit, or x28, which has the thread's own values, anything else at any time.
An instruction that isn't known here is an error, and so is one that names x18, which belongs to macOS."""
import struct

M = (1 << 64) - 1
E, FLAGS = 31, 32  # the place of sp among the registers, and that of the flags
KEPT = range(19, 31)
GIVEN = 0, 1, 2, 3, 4, 5, 7, 8  # what a function may be given; x6 is only for what it gives
RETURN = 0xD65F03C0


class Differs(Exception):
    pass


def signed(value, bits):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value >> bits - 1 else value


# --- what an instruction is

(ADD, WIDE, LOGIC, FIELD, PICK, MULTIPLY, TWO, ONE, CARRY, COMPARE, MEMORY, ATOMIC, VECTOR, FLAG, NOTHING, EXTRACT,
 JUMP, CALL, WHEN, ZERO, BIT, REGISTER, TRAP, HERE, PAGE) = range(25)


def ones(n, r, s, wide):
    """The number that a logical instruction holds as n:immr:imms."""
    length = (n << 6 | ~s & 63).bit_length() - 1
    if length < 1:
        return None
    size = 1 << length
    s, r = s & size - 1, r & size - 1
    if s == size - 1:
        return None
    one = (1 << s + 1) - 1
    one = (one >> r | one << size - r) & (1 << size) - 1
    bits = 64 if wide else 32
    return sum(one << at for at in range(0, bits, size)) if size <= bits else None


def meaning(w):
    """The instruction in parts, or None if it isn't known."""
    d, n, m, wide, two = w & 31, w >> 5 & 31, w >> 16 & 31, w >> 31, w >> 30 & 1
    says = w >> 29 & 1
    group = w >> 25 & 15
    if w >> 26 & 31 == 5:
        return (CALL if wide else JUMP), signed(w, 26)
    if w & 0xFF000010 == 0x54000000:
        return (WHEN, w & 15, signed(w >> 5, 19)) if w & 15 < 14 else None
    if w & 0x7E000000 == 0x34000000:
        return ZERO, w >> 24 & 1, 64 if wide else 32, d, signed(w >> 5, 19)
    if w & 0x7E000000 == 0x36000000:
        return BIT, w >> 24 & 1, (wide << 5) | w >> 19 & 31, d, signed(w >> 5, 14)
    if w & 0xFF9FFC1F == 0xD61F0000 and w >> 21 & 3 < 3:
        return REGISTER, w >> 21 & 3, n  # br, blr, ret
    if w >> 16 == 0 or w & 0xFFE0001F == 0xD4200000:
        return TRAP, w
    if w & 0x9F000000 == 0x10000000:
        return HERE, d, signed((w >> 5 & 0x7FFFF) << 2 | w >> 29 & 3, 21)
    if w & 0x9F000000 == 0x90000000:
        return PAGE, d
    bits = 64 if wide else 32
    if w >> 23 & 63 == 0x22:  # add and sub of a number
        return ADD, bits, two, says, d, n, None, (w >> 10 & 0xFFF) << (12 if w >> 22 & 1 else 0), None
    if w >> 23 & 63 == 0x24:  # and, orr, eor and ands of a number
        number = ones(w >> 22 & 1, w >> 16 & 63, w >> 10 & 63, wide) if wide or not w >> 22 & 1 else None
        return None if number is None else (LOGIC, bits, w >> 29 & 3, d, n, None, number, 0)
    if w >> 23 & 63 == 0x25:
        kind, part = w >> 29 & 3, w >> 21 & 3
        return None if kind == 1 or part > 1 and not wide else (WIDE, bits, kind, d, (w >> 5 & 0xFFFF) << 16 * part, 16 * part)
    if w >> 23 & 63 == 0x26:
        kind = w >> 29 & 3
        return None if kind == 3 or w >> 22 & 1 != wide or not wide and (w >> 21 & 1 or w >> 15 & 1) else (
            FIELD, bits, kind, d, n, w >> 16 & 63, w >> 10 & 63)
    if w & 0x7FA00000 == 0x13800000:
        return (EXTRACT, bits, d, n, m, w >> 10 & 63) if w >> 22 & 1 == wide and (wide or not w >> 15 & 1) else None
    kind, amount = w >> 22 & 3, w >> 10 & 63
    if w & 0x1F000000 == 0x0A000000:
        return (LOGIC, bits, w >> 29 & 3, d, n, m, (kind, amount), w >> 21 & 1) if wide or amount < 32 else None
    if w & 0x1F200000 == 0x0B000000:
        return (ADD, bits, two, says, d, n, m, (kind, amount), None) if kind < 3 and (wide or amount < 32) else None
    if w & 0x1FE00000 == 0x0B200000:
        return (ADD, bits, two, says, d, n, m, (0, w >> 10 & 7), w >> 13 & 7) if w >> 10 & 7 < 5 else None
    part = w >> 21 & 0xFF
    if part == 0xD0 and w >> 10 & 63 == 0:
        return CARRY, bits, two, says, d, n, m
    if w & 0xFFE07C10 == 0xBA000400:
        return FLAG, w & ~0x3E0, n
    if part == 0xD2 and says and not w & 0x410:
        return COMPARE, bits, two, n, m, w >> 11 & 1, w >> 12 & 15, w & 15
    if part == 0xD4 and not says and not w >> 11 & 1:
        return PICK, bits, two, w >> 10 & 1, d, n, m, w >> 12 & 15
    if part == 0xD6 and not says:
        if two:
            return (ONE, bits, amount, d, n) if m == 0 and amount < 6 and (wide or amount != 3) else None
        return (TWO, bits, amount, d, n, m) if amount in (2, 3, 8, 9, 10, 11) else None
    if w & 0x7F000000 == 0x1B000000:
        kind = w >> 21 & 7
        good = kind == 0 or wide and (kind in (1, 5) or kind in (2, 6) and not w >> 15 & 1)
        return (MULTIPLY, bits, kind << 1 | w >> 15 & 1, d, n, m, w >> 10 & 31) if good else None
    if w in (0xD500401F, 0xD500405F):  # cfinv and axflag
        return FLAG, w, None
    if w == 0xD503201F:
        return NOTHING,
    if w & 0xFFFFF09F == 0xD503309F and w >> 5 & 3 in (1, 2):  # dmb and isb
        return ATOMIC, w, None, (), None, 0
    if group & 5 == 4:
        return moves(w, d, n, m)
    if group & 7 == 7:
        return vector(w, d, n, m)
    return None


def moves(w, d, n, m):
    """A load or a store: its size, whether it is a load and what of, how the address is made, and what goes back to it."""
    size, floats, kind = w >> 30, w >> 26 & 1, w >> 22 & 3
    if w >> 27 & 7 == 5 and not w >> 25 & 1:  # two of them
        how = w >> 23 & 3
        if how == 0 or size == 3 or size == 1 and not floats:
            return None
        bytes_ = 4 << size if floats else 4 << (size >> 1)
        return (MEMORY, bytes_, w >> 22 & 1, floats, 0, (d, w >> 10 & 31), n, signed(w >> 15, 7) * bytes_, None, how)
    if w & 0x3F200C00 == 0x38200000 and w >> 12 & 15 < 9:  # ldadd and such, and swp
        return ATOMIC, w & ~0x1F03FF, n, (m,), d, 8 << size
    if w >> 27 & 7 == 7 and not w >> 25 & 1:
        if floats:
            if kind > 1 and size:
                return None
            bytes_, load, grows = 16 if kind > 1 else 1 << size, kind & 1, 0
        else:
            if size == 3 and kind > 1 or size == 2 and kind == 3:
                return None
            bytes_, load, grows = 1 << size, kind > 0, (0, 0, 64, 32)[kind]
        if w >> 24 & 1:
            return MEMORY, bytes_, load, floats, grows, (d,), n, (w >> 10 & 0xFFF) * bytes_, None, 2
        how = w >> 10 & 3
        if not w >> 21 & 1:
            return None if how == 2 else (MEMORY, bytes_, load, floats, grows, (d,), n, signed(w >> 12, 9), None, how or 2)
        if how == 2:
            option, scale = w >> 13 & 7, bytes_.bit_length() - 1 if w >> 12 & 1 else 0
            return (MEMORY, bytes_, load, floats, grows, (d,), n, 0, (m, option, scale), 2) if option & 2 else None
        return None
    if w & 0x3FA07C00 == 0x08A07C00:  # cas
        return ATOMIC, w & ~0x1F03FF, n, (m, d), m, 8 << size
    if w & 0x3FFFFC00 == 0x08DFFC00:  # ldar
        return ATOMIC, w & ~0x3FF, n, (), d, 8 << size
    if w & 0x3FFFFC00 == 0x089FFC00:  # stlr
        return ATOMIC, w & ~0x3FF, n, (d,), None, 0
    return None


def vector(w, d, n, m):
    """One on the vector registers. Those only move from one place to another here, so it is enough to know what it reads of
    the others: the whole of up to four vector registers count as read. What it gives: v, x or f(lags)."""
    if w & 0xFFFFFC00 in (0x9E670000, 0x1E270000):
        return VECTOR, "to", w, d, n, 64 if w >> 31 else 32
    if w & 0xFFFFFC00 in (0x9E660000, 0x1E260000):
        return VECTOR, "from", w, d, n, 64 if w >> 31 else 32
    if w & 0xFFFFFFE0 == 0x2F00E400 or w & 0xFFFFFFE0 == 0x6F00E400:
        return VECTOR, "zero", w, d, n, 0
    if w & 0xFFE08400 == 0x6E000400 and w >> 16 & 7 == 4:  # mov.s a[i], b[j]
        return VECTOR, "lane", w, d, n, (w >> 19 & 3, w >> 13 & 3)
    if w & 0xFFEFFC00 == 0x4E080400:
        return VECTOR, "both", w, d, n, w >> 20 & 1
    if w & 0x5F20FC00 == 0x1E200000 and not w >> 29 & 1:  # between an integer and a float
        into = w >> 16 & 7
        if into in (2, 3):
            return VECTOR, "x to v", w & ~0x3E0, d, n, 64 if w >> 31 else 32
        return (VECTOR, "v to x", w, d, n, 64 if w >> 31 else 32) if into in (0, 1) else None
    if w & 0x5F200000 == 0x1E000000:
        return None
    if w & 0xFF20FC07 == 0x1E202000:
        return VECTOR, "v to f", w, d, n, 0
    if w & 0xFF200C00 in (0x1E200400, 0x1E200C00):  # fccmp and fcsel
        return None
    if w & 0xBFE0FC00 == 0x0E003C00:  # umov
        return VECTOR, "v to x", w, d, n, 64
    if w & 0xBFE0FC00 in (0x0E000C00, 0x0E001C00):  # dup and ins of a register
        return VECTOR, "x to v", w & ~0x3E0, d, n, 64
    if w >> 24 & 0x9F in (0x0E, 0x0F) or w >> 24 & 0xDF in (0x5E, 0x5F) or w >> 24 & 0xFF in (0x1E, 0x1F):
        return VECTOR, "v", w, d, n, 0
    return None


# --- the terms

LASTING = {"n", "start", "at", "sym", "code", "spoilt"}
LEAVES = {"here", "gives", "since", "read", "given", "write", "seen"}
MOST = 60  # facts that are taken along
SWAPS = {"add", "adds", "and", "or", "xor"}


class Terms:
    """Each term is a number, the same one for the same term. `what` has the operation, its numbers, and the terms that it is
    of, and `width` how many bits can be other than zero. `lasts` are those that hold all through a run of the function."""

    def __init__(self):
        self.known, self.what, self.width, self.lasts, self.numbers = {}, [], [], [], {}
        self.zero, self.one = self.number(0), self.number(1)

    def make(self, width, name, more=(), *of):
        what = name, more, *of
        it = self.known.get(what)
        if it is None:
            it = self.known[what] = len(self.what)
            self.what.append(what)
            self.width.append(width)
            self.lasts.append(name in LASTING or name in ("plus", "wide") and self.lasts[of[0]])
        return it

    def number(self, n):
        it = self.numbers.get(n)
        if it is None:
            it = self.numbers[n] = self.make(n.bit_length(), "n", n)
        return it

    def value(self, a):
        what = self.what[a]
        return what[1] if what[0] == "n" else None

    def plus(self, a, n):
        n &= M
        what = self.what[a]
        if what[0] == "n":
            return self.number(what[1] + n & M)
        if what[0] == "plus":
            a, n = what[2], what[1] + n & M
        return self.make(64, "plus", n, a) if n else a

    def add(self, a, b):
        for a, b in ((a, b), (b, a)):
            if self.what[b][0] == "n":
                return self.plus(a, self.what[b][1])
        return self.make(64, "add", (), *sorted((a, b)))

    def minus(self, a, b):
        if self.what[b][0] == "n":
            return self.plus(a, -self.what[b][1])
        return self.zero if a == b else self.make(64, "minus", (), a, b)

    def low(self, bits, a):
        if self.width[a] <= bits:
            return a
        what = self.what[a]
        if what[0] == "n":
            return self.number(what[1] & (1 << bits) - 1)
        return self.make(bits, "low", bits, what[2] if what[0] == "low" else a)

    def shifted(self, bits, kind, amount, a):
        a = self.low(bits, a)
        n = self.value(a)
        if n is not None and kind < 3:
            return self.number((n << amount if kind == 0 else n >> amount if kind == 1 else signed(n, bits) >> amount) & (1 << bits) - 1)
        return self.make(bits, "shift", (bits, kind, amount), a) if amount else a

    def logic(self, bits, kind, a, b):
        x, y = self.value(a), self.value(b)
        if x is not None and y is not None:
            return self.number((x & y, x | y, x ^ y)[kind])
        if a == b:
            return self.zero if kind == 2 else a
        if y is not None:
            a, b, x = b, a, y
        if x == 0:
            return self.zero if kind == 0 else b
        if kind == 0 and x is not None and x & x + 1 == 0:
            return self.low(x.bit_length(), b)
        width = min(self.width[a], self.width[b]) if kind == 0 else max(self.width[a], self.width[b])
        return self.make(width, ("and", "or", "xor")[kind], (), *sorted((a, b)))

    # The flags: those of an addition, a subtraction, or of something that is only compared with zero.

    def flags_of(self, bits, a):
        return self.make(4, "looks", bits, a)

    def flags_add(self, bits, a, b):
        if self.zero in (a, b):
            return self.flags_of(bits, b if a == self.zero else a)
        return self.make(4, "adds", bits, *sorted((a, b)))

    def flags_minus(self, bits, a, b):
        n = self.value(b)
        # Adding the opposite carries and overflows alike, but for 0 and the least number.
        if n and n != 1 << bits - 1:
            return self.flags_add(bits, a, self.number((1 << bits) - n))
        return self.make(4, "subs", bits, a, b)

    def is_zero(self, a):
        """A condition: a term, and whether it is the opposite of that."""
        what = self.what[a]
        if what[0] == "n":
            return (self.one if what[1] == 0 else self.zero), False
        if what[0] == "is":
            return what[2], not what[1]
        return self.make(1, "none", (), a), False

    def bit(self, a, number):
        what = self.what[a]
        while what[0] == "low" and number < what[1]:
            a = what[2]
            what = self.what[a]
        if self.width[a] <= number:
            return self.zero, False
        return self.make(1, "bit", number, a), False

    def holds(self, when, flags):
        """The condition of a b.cond. eq, cs, mi, vs, hi, ge and gt are even, and after each comes its opposite."""
        opposite, when = bool(when & 1), when >> 1
        what = self.what[flags]
        if what[0] == "looks" or what[0] == "subs" and what[3] == self.zero:
            bits, a = what[1], what[2]
            if when == 0:
                it = self.is_zero(a)
            elif when in (2, 5):
                it = self.bit(a, bits - 1)
                opposite ^= when == 5
            elif when == 6:
                it = self.make(1, "above", bits, a), False
            elif when == 3 or what[0] == "looks":
                it = self.zero, False
            else:
                it = (self.one, False) if when == 1 else self.is_zero(a)
                opposite ^= when == 4
        else:
            it = self.make(1, "holds", when, flags), False
        return it[0], it[1] ^ opposite

    def is_so(self, it):
        """A condition as a number, one or zero."""
        term, opposite = it
        n = self.value(term)
        return self.number(n ^ opposite) if n is not None else self.make(1, "is", opposite, term)

    def pick(self, it, a, b):
        term, opposite = it
        if a == b:
            return a
        if self.value(term) is not None:
            return a if self.value(term) ^ opposite else b
        if opposite:
            a, b = b, a
        return self.make(max(self.width[a], self.width[b]), "pick", (), term, a, b)


# --- one side, as it runs

class Side:
    """What the registers and the function's own stack hold. `writes` and `reads` are all of those so far, as terms, and
    `count` is their number."""
    __slots__ = "x", "v", "stack", "writes", "reads", "count"

    def copy(self):
        it = Side()
        it.x, it.v, it.stack = self.x[:], self.v[:], dict(self.stack)
        it.writes, it.reads, it.count = self.writes, self.reads, self.count
        return it


def forget(side, saved):
    """After what can write anywhere, only the caller's registers are still where they were put."""
    side.stack = {at: it for at, it in side.stack.items() if it[1] in saved}


def overlaps(stack, at, size):
    return [there for there in range(at - 15, at + size) if there in stack and there + stack[there][0] > at]


def stores(t, side, start, saved, base, more, size, value):
    side.count += 1
    held, top = [], side.writes
    # Two next to each other that don't touch count as if the lower one came first.
    while True:
        what = t.what[top]
        if what[0] != "write" or what[3] != base or signed(what[1][0], 64) < signed(more + size, 64):
            break
        held.append(what)
        top = what[2]
    top = t.make(0, "write", (more, size), top, base, value)
    for what in reversed(held):
        top = t.make(0, "write", what[1], top, base, what[4])
    side.writes = top
    if base == start:
        at = signed(more, 64)
        for there in overlaps(side.stack, at, size):
            del side.stack[there]
        side.stack[at] = size, value
    else:
        forget(side, saved)


def loads(t, side, start, base, more, size):
    if base == start:
        at = signed(more, 64)
        held = side.stack.get(at)
        if held and held[0] == size:
            return held[1]
        after = side.writes
        while True:  # past those that are elsewhere on the stack
            what = t.what[after]
            if what[0] != "write" or what[3] != start:
                break
            there = signed(what[1][0], 64)
            if there < at + size and at < there + what[1][1]:
                break
            after = what[2]
        value = t.make(8 * size, "read", (more, size), after, base)
        if not held and not overlaps(side.stack, at, size):
            side.stack[at] = size, value
        return value
    side.count += 1
    value = t.make(8 * size, "read", (more, size), side.writes, base)
    held, top = [], side.reads
    while True:
        what = t.what[top]
        if what[0] != "seen":
            break
        last = t.what[what[3]]
        if last[2] != side.writes or last[3] != base or signed(last[1][0], 64) < signed(more + size, 64):
            break
        held.append(what[3])
        top = what[2]
    top = t.make(0, "seen", (), top, value)
    for it in reversed(held):
        top = t.make(0, "seen", (), top, it)
    side.reads = top
    return value


def split(t, a):
    what = t.what[a]
    return (what[2], what[1]) if what[0] == "plus" else (t.zero, what[1]) if what[0] == "n" else (a, 0)


def extended(t, option, a):
    if option & 3 == 3:
        return a
    if not option & 4:
        return t.low(8 << option, a)
    a = t.low(8 << (option & 3), a)
    n = t.value(a)
    return t.number(signed(n, 8 << (option & 3)) & M) if n is not None else t.make(64, "extend", option, a)


def does(t, side, it, start, saved):
    """Runs an instruction that only goes on to the next one."""
    kind, x = it[0], side.x

    def of(r):
        return t.zero if r == 31 else x[r]

    def put(r, value):
        if r in (18, 27, 28):
            raise Differs(f"x{r} is written")
        if r != 31:
            x[r] = value

    if kind == MEMORY:
        _, size, load, floats, grows, those, n, more, index, how = it
        base = x[n]
        if how & 1:  # 1 is after, 3 is before
            put_back = t.plus(base, more)
        address = base if how == 1 else t.plus(base, more)
        if index:
            m, option, scale = index
            address = t.add(address, t.shifted(64, 0, scale, extended(t, option, of(m))))
        base, more = split(t, address)
        if load:
            values = [loads(t, side, start, base, more + size * i & M, size) for i in range(len(those))]
        elif floats:
            values = [side.v[r] if size == 16 else t.low(8 * size, bits_of(t, side.v[r])) for r in those]
        else:
            values = [t.low(8 * size, of(r)) for r in those]
        if how & 1:
            if load and not floats and n in those or n == 18:
                raise Differs("an address goes back to where a load goes")
            x[n] = put_back
        if not load:
            for i, value in enumerate(values):
                stores(t, side, start, saved, base, more + size * i & M, size, value)
        elif floats:
            for r, value in zip(those, values):
                side.v[r] = value if size == 16 else as_vector(t, value)
        else:
            if len(those) == 2 and those[0] == those[1]:
                raise Differs("one register is loaded twice")
            for r, value in zip(those, values):
                if grows:
                    value = t.make(grows, "grow", (8 * size, grows), value)
                put(r, value)
        return
    if kind == ADD:
        _, bits, minus, says, d, n, m, how, option = it
        a = x[n] if m is None or option is not None else of(n)
        if m is None:
            b = t.number(how)
        elif option is None:
            b = t.shifted(bits, how[0], how[1], of(m))
        else:
            b = t.shifted(bits, 0, how[1], extended(t, option, of(m)))
        if bits == 32:
            a, b = t.low(32, a), t.low(32, b)
            if minus and t.value(b):
                value = t.add(a, t.number((1 << 32) - t.value(b)))
            else:
                value = t.minus(a, b) if minus else t.add(a, b)
            value = t.low(32, value)
        else:
            value = t.minus(a, b) if minus else t.add(a, b)
        if says:
            x[FLAGS] = t.flags_minus(bits, a, b) if minus else t.flags_add(bits, a, b)
            put(d, value)
        elif d == 31 and (m is None or option is not None):
            x[31] = value
        else:
            put(d, value)
        return
    if kind == LOGIC:
        _, bits, which, d, n, m, how, opposite = it
        a = t.low(bits, of(n))
        if m is None:
            b = t.number(how)
        else:
            b = t.shifted(bits, how[0], how[1], of(m))
            if opposite:
                number = t.value(b)
                b = t.number(number ^ (1 << bits) - 1) if number is not None else t.make(bits, "not", bits, b)
        value = t.logic(bits, which % 3, a, b)
        if which == 3:
            x[FLAGS] = t.flags_of(bits, value)
        if d == 31 and m is None and which != 3:
            x[31] = value
        else:
            put(d, value)
        return
    if kind == WIDE:
        _, bits, which, d, number, part = it
        if which == 0:
            put(d, t.number(~number & (1 << bits) - 1))
        elif which == 2:
            put(d, t.number(number))
        else:
            old = t.low(bits, of(d))
            held = t.value(old)
            if held is not None:
                put(d, t.number(held & ~(0xFFFF << part) | number))
            else:
                put(d, t.make(bits, "part", (part, number), old))
        return
    if kind == FIELD:
        _, bits, which, d, n, r, s = it
        a = t.low(bits, of(n))
        if which == 2 and r == 0:
            value = t.low(s + 1, a)
        elif which == 1:
            old = t.low(bits, of(d))
            value = t.low(s + 1, a) if r == 0 and old == t.zero else t.make(bits, "insert", (bits, r, s), old, a)
        elif a == t.zero:
            value = a
        else:
            value = t.make(s - r + 1 if which == 2 and s >= r else bits, "field", (bits, which, r, s), a)
        put(d, value)
        return
    if kind == PICK:
        _, bits, opposite, more, d, n, m, when = it
        a, b = t.low(bits, of(n)), t.low(bits, of(m))
        so = t.holds(when, x[FLAGS])
        full = (1 << bits) - 1
        if when > 13:
            raise Differs("a condition that always holds")
        if opposite:
            held = t.value(b)
            b = t.number(held ^ full) if held is not None else t.make(bits, "not", bits, b)
        if more:
            b = t.low(bits, t.plus(b, 1))
        put(d, t.is_so((so[0], not so[1])) if a == t.zero and b == t.one else t.pick(so, a, b))
        return
    if kind == MULTIPLY:
        _, bits, which, d, n, m, a = it
        n, m, a = (t.low(bits, of(r)) for r in (n, m, a))
        for one, two in ((n, m), (m, n)):
            by = t.value(two)
            if which == 0 and a == t.zero and by and by & by - 1 == 0:  # madd with a power of two
                put(d, t.shifted(bits, 0, by.bit_length() - 1, one))
                return
        put(d, t.make(bits, "multiply", (bits, which), n, m, a))
        return
    if kind in (TWO, EXTRACT):
        _, bits, which, d, n, m = it if kind == TWO else (it[0], it[1], (it[5],), *it[2:5])
        put(d, t.make(bits, "two", (bits, which), t.low(bits, of(n)), t.low(bits, of(m))))
        return
    if kind == ONE:
        _, bits, which, d, n = it
        put(d, t.make(7 if which > 3 else bits, "one", (bits, which), t.low(bits, of(n))))
        return
    if kind == CARRY:
        _, bits, minus, says, d, n, m = it
        those = t.low(bits, of(n)), t.low(bits, of(m)), x[FLAGS]
        if says:
            x[FLAGS] = t.make(4, "carry says", (bits, minus), *those)
        put(d, t.make(bits, "carry", (bits, minus), *those))
        return
    if kind == COMPARE:
        _, bits, minus, n, m, is_number, when, otherwise = it
        if when > 13:
            raise Differs("a condition that always holds")
        a, b = t.low(bits, of(n)), t.number(m) if is_number else t.low(bits, of(m))
        so = t.holds(when, x[FLAGS])
        x[FLAGS] = t.pick(so, t.flags_minus(bits, a, b) if minus else t.flags_add(bits, a, b), t.make(4, "flags", otherwise))
        return
    if kind == FLAG:
        _, word, n = it
        x[FLAGS] = t.make(4, "flag", word, x[FLAGS], t.zero if n is None else of(n))
        return
    if kind == ATOMIC:
        _, word, n, those, into, bits = it
        side.count += 1
        side.writes = t.make(0, "atomic", word, side.writes, t.zero if n is None else x[n], *(of(r) for r in those))
        forget(side, saved)
        if into is not None:
            put(into, t.make(bits, "given", (), side.writes))
        return
    if kind == VECTOR:
        _, how, word, d, n, more = it
        v = side.v
        if how == "to":
            v[d] = as_vector(t, t.low(more, of(n)))
        elif how == "from":
            put(d, t.low(more, bits_of(t, v[n])))
        elif how == "zero":
            v[d] = as_vector(t, t.zero)
        elif how == "lane":
            quarters = [quarter(t, v[d], i) for i in range(4)]
            quarters[more[0]] = quarter(t, v[n], more[1])
            v[d] = whole(t, quarters)
        elif how == "both":
            v[d] = whole(t, [quarter(t, v[n], 2 * more + i % 2) for i in range(4)])
        else:
            those = (v[d], v[n], v[word >> 16 & 31], v[word >> 10 & 31])
            if how == "x to v":
                v[d] = t.make(128, "vector", word, t.low(more, of(n)), v[d])
            elif how == "v to x":
                put(d, t.make(more, "vector", word, *those))
            elif how == "v to f":
                x[FLAGS] = t.make(4, "vector", word, *those)
            else:
                v[d] = t.make(128, "vector", word, *those)
        return
    if kind != NOTHING:
        raise Differs("an instruction that isn't known")


def as_vector(t, a):
    """A vector register with this in its low bits, and zeros above."""
    return t.make(128, "wide", (), a)


def bits_of(t, v):
    what = t.what[v]
    return what[2] if what[0] == "wide" else v


def quarter(t, v, i):
    what = t.what[v]
    return what[2 + i] if what[0] == "quarters" else t.make(32, "quarter", i, v)


def whole(t, quarters):
    first = t.what[quarters[0]]
    if first[0] == "quarter" and all(t.what[q] == ("quarter", i, first[2]) for i, q in enumerate(quarters)):
        return first[2]
    return t.make(128, "quarters", (), *quarters)


# --- both sides together

UNKNOWN = 1 << 40  # a depth that nothing can have
RED_ZONE = 128  # the bytes below sp that a signal leaves alone
OVERFLOW = 1  # of the runtime's routines, the one that ends the process as the stack is full

MOST_JUMPS = 1000  # from one thing that both have to do to the next: more may never end


class Before:
    """A function as the compiler wrote it."""

    def __init__(self, contents, references):
        self.words = struct.unpack("<%dI" % (len(contents) // 4), contents)
        self.refers = {offset // 4: target for offset, _, target in references}


class Function:
    """`before` is a Before, `made` the program that was linked (see test_shrink.Object), and `address` where it should be there.
    `alike` gives the addresses that a symbol can have. The one that is taken for it is in `meets`, and has to be so everywhere.

    After `check`, `lost` says that before it looks at some place whether the stack has room, and after it doesn't, and `asks`
    for how much it asks after. `leads` has where it goes when it calls something, and how far sp is below where it was at the
    start, and `deepest` the most of that. A depth that isn't known is UNKNOWN."""

    def __init__(self, before, made, address, alike, late=False, again=False, loops=False, beside=False):
        self.late, self.again, self.loops, self.beside, self.ways = late, again, loops, beside, 0
        self.before, self.made, self.address, self.end = before, made, address, made.after(address)
        self.fits, self.alike, self.meets, self.leads, self.deepest, self.lost, self.asks = {}, alike, {}, set(), 0, False, None

    def check(self):
        self.crossings()
        while True:
            told = len(self.meets)
            self.leads, self.deepest, self.lost, self.asks = set(), 0, False, None
            try:
                self.once()
                if len(self.meets) == told:
                    return
            except Differs:
                if len(self.meets) == told:
                    raise
            # What an address stands for is in the terms, so they are made anew once more is known.

    def crossings(self):
        """The places before that more than one way leads to, or with `loops` only those that something further on leads to:
        then more is known at each, but there are more ways, and it gives up if there are too many."""
        words, refers = self.before.words, self.before.refers
        comes, pending, begins = {0: 1}, [0], set()
        while pending:
            at = pending.pop()
            check(at < len(words), "it goes on behind the function")
            it = MEANING(words[at])
            check(it, f"an instruction that isn't known: {words[at]:#x}")
            kind, those = it[0], [at + 1]
            if kind == JUMP:
                those = [] if at in refers else [at + it[1]]
            elif kind in (WHEN, ZERO, BIT):
                those.append(at + it[-1])
            elif kind == TRAP or kind == REGISTER and it[1] == 2:
                those = []
            elif kind == REGISTER and it[1] == 0:
                those = list(range(at + 1, at + 1 + self.choices(at)))
            for to in those:
                check(to >= 0, "it goes on before the function")
                comes[to] = comes.get(to, 0) + 1
                if to <= at:
                    begins.add(to)
                if comes[to] == 1:
                    pending.append(to)
        self.cuts = begins if self.loops else {at for at, number in comes.items() if number > 1}

    def choices(self, at):
        words, refers, after = self.before.words, self.before.refers, at + 1
        while after < len(words) and words[after] >> 26 == 5 and after not in refers:
            after += 1
        check(after > at + 1, "a jump to what a register says")
        return after - at - 1

    def once(self):
        t = self.t = Terms()
        first = Side()
        self.entry = [t.make(64, "start", r) for r in range(33)]
        self.start, self.empty = self.entry[E], t.make(64, "spoilt", ("old", 6))
        self.saved = {self.entry[r] for r in KEPT if r not in (27, 28)}
        nothing = t.make(0, "nothing")
        first.x, first.v = self.entry[:], [t.make(128, "given", r) for r in range(32)]
        first.stack, first.writes, first.reads, first.count = {}, nothing, nothing, 0
        self.same_terms, self.facts = set(), {}
        old, new = first, first.copy()
        self.spoil(old, new)
        self.places, self.known, self.pending, self.stays = {}, {}, [], {}
        self.arrive(None, 0, self.address, old, new, True)
        while self.pending:
            place = self.pending.pop()
            old, new = self.enter(place)
            self.run(place, old, new)
        self.ends()

    def spoil(self, old, new, *also):
        """What a call may leave in x9-x17 and the flags, which nothing may read. Nor x18, which macOS changes. As nothing before
        reads one, it does no harm that they go by one name in the whole function."""
        for side, name in ((old, "old"), (new, "new")):
            for r in (6, *range(9, 19), FLAGS, *also):
                side.x[r] = self.t.make(4 if r == FLAGS else 64, "spoilt", (name, r))

    # Where ways meet. A place is one before and one after, and `held` says of each register and place on the stack what it
    # holds there: what lasts, or a term of this place that others may have too.

    def arrive(self, since, here, there, old, new, moved):
        way = self.t.what[new.x[30]]
        place = here, there, way[1][1] if way[0] == "code" else None
        if since is not None and not moved:
            self.stays.setdefault(since, set()).add(place)
        t = self.t
        if self.facts:
            old.x, new.x = [self.fact(a) for a in old.x], [self.fact(a) for a in new.x]
        for r, (a, b) in enumerate(zip(old.x, new.x)):
            if a == self.empty:
                old.x[r] = b
            elif a != b:
                self.is_same(a, b)  # which may find where a symbol is
        comes = {("x", r): a for r, a in enumerate(old.x)}
        comes.update((("y", r), a) for r, a in enumerate(new.x))
        comes.update((("v", r), a) for r, a in enumerate(old.v))
        comes.update((("w", r), a) for r, a in enumerate(new.v))
        comes.update((("s", at, size), a) for at, (size, a) in old.stack.items())
        comes.update((("t", at, size), a) for at, (size, a) in new.stack.items())
        held, after, names = self.places.get(place), {}, {}
        for where in held or comes:  # in the same order each time, as the first of those that are the same names them
            a = comes.get(where)
            if a is None:
                continue
            if held is None:
                key = a
            else:
                key = a, held[where]
            if t.lasts[a] and (held is None or a == held[where]):
                after[where] = a
                continue
            name = names.get(key)
            if name is None:
                width = t.width[a] if held is None else max(t.width[a], t.width[held[where]])
                name = names[key] = t.make(width, "here", (place, where, width))
            after[where] = name
        facts = self.carried(comes, after) if self.facts else {}
        if held is not None:
            facts = {term: so for term, so in self.known[place].items() if facts.get(term) == so}
        if after != held or facts != self.known[place]:
            self.places[place], self.known[place] = after, facts
            if place not in self.pending:
                self.pending.append(place)

    def carried(self, comes, after):
        """The conditions that are known, in the terms of the place that it comes to."""
        t, names = self.t, {}
        for where, a in after.items():
            names.setdefault(comes[where], a)

        def anew(a):
            if a in names:
                return names[a]
            if t.lasts[a]:
                return a
            name, more, *of = t.what[a]
            # Each only once, as a term can be in another one along very many ways.
            of = [None] if name in LEAVES or not of else [anew(b) for b in of]
            names[a] = None if None in of else t.make(t.width[a], name, more, *(sorted(of) if name in SWAPS else of))
            return names[a]

        facts = {}
        for a, so in list(self.facts.items())[-MOST:]:
            if (b := anew(a)) is not None:
                facts[b] = so
        return facts

    def enter(self, place):
        old, new = Side(), Side()
        held = self.places[place]
        old.x, new.x = ([held[which, r] for r in range(33)] for which in "xy")
        old.v, new.v = ([held[which, r] for r in range(32)] for which in "vw")
        old.stack = {where[1]: (where[2], a) for where, a in held.items() if where[0] == "s"}
        new.stack = {where[1]: (where[2], a) for where, a in held.items() if where[0] == "t"}
        for side in (old, new):
            side.writes = side.reads = self.t.make(0, "since", place)
            side.count = 0
        return old, new

    def ends(self):
        """No loop may go on before while nothing happens after: it would never come to what follows there."""
        done, path = set(), set()
        for first in self.stays:
            pending = [(first, False)]
            while pending:
                place, is_over = pending.pop()
                if is_over:
                    path.discard(place)
                    done.add(place)
                elif place in path:
                    raise Differs("a loop is only there before")
                elif place not in done:
                    path.add(place)
                    pending.append((place, True))
                    pending.extend((it, False) for it in self.stays.get(place, ()))

    def is_same(self, a, b, strictly=False):
        """Whether the terms are the same, if an address after is that of a symbol before. What was never put in x6 before may
        be anything after, if not `strictly`."""
        if a == b or (a, b) in self.same_terms:
            return True
        what, pending, found, been = self.t.what, [(a, b)], [], set()
        given = False
        while pending:
            a, b = pending.pop()
            if a == b or (a, b) in self.same_terms or (a, b) in been:
                continue
            been.add((a, b))
            if self.facts:
                was, a, b = (a, b), self.fact(a), self.fact(b)
                given = given or was != (a, b)
                if a == b:
                    continue
            if a == self.empty and not strictly:
                given = True
                continue
            one, two = what[a], what[b]
            if one[0] == "sym" and two[0] == "at" and two[1] in self.fit(one[1]):
                self.meet(one[1], two[1])
            elif one[:2] != two[:2] or len(one) != len(two) or len(one) == 2:
                return False
            elif one[0] in SWAPS and not self.is_same(one[2], two[2], strictly):
                pending += (one[2], two[3]), (one[3], two[2])
            else:
                pending += zip(one[2:], two[2:])
            found.append((a, b))
        if not given:
            self.same_terms.update(found)
        return True

    def told(self, a):
        """Whether the condition holds on this way, if the ones that are known say so."""
        so = self.facts.get(a)
        if so is not None or not self.facts:
            return so
        what = self.t.what
        one = what[a]
        if one[0] in ("none", "holds"):
            if one[0] == "none":
                n = self.number_of(one[2])
                return None if n is None else n == 0
            flags = what[one[2]]
            if flags[0] in ("adds", "subs"):
                n, m = self.number_of(flags[2]), self.number_of(flags[3])
                if n is not None and m is not None:
                    return is_met(one[1], flags_from(flags[0], flags[1], n, m))
            fit = {is_met(one[1], flags) for flags in FLAGS_OF.get(what[one[2]][0], EVERY)
                   if all(what[b][0] != "holds" or what[b][2] != one[2] or is_met(what[b][1], flags) == so
                          for b, so in self.facts.items())}
            return fit.pop() if len(fit) == 1 else None

    def number_of(self, a):
        """The number that the term is on this way, if one of the conditions was that it is the same as that."""
        t = self.t
        if (n := t.value(a)) is not None:
            return n
        for b, so in self.facts.items():
            what = t.what[b]
            if so and what[0] == "none" and what[2] == a:
                return 0
            if so and what[0] == "holds" and what[1] == 0 and t.what[what[2]][0] in ("adds", "subs"):
                name, bits, one, two = t.what[what[2]]
                for one, two in ((one, two), (two, one)):
                    if one == a and (n := t.value(two)) is not None and t.width[a] <= bits:
                        return n if name == "subs" else -n & (1 << bits) - 1

    def fact(self, a):
        """What the term is on this way, where it is known which conditions held."""
        what = self.t.what[a]
        while what[0] in ("is", "pick") and (so := self.told(what[2])) is not None:
            if what[0] == "is":
                return self.t.number(so ^ what[1])
            a = what[3] if so else what[4]
            what = self.t.what[a]
        return a

    def meet(self, symbol, address):
        check(self.meets.setdefault(symbol, address) == address, f"{symbol} has two places")

    def fit(self, symbol):
        if symbol not in self.fits:
            self.fits[symbol] = self.alike(symbol)
        return self.fits[symbol]

    def address_of(self, symbol):
        address = self.meets.get(symbol)
        if address is None and len(self.fit(symbol)) == 1:
            address, = self.fits[symbol]
            self.meets[symbol] = address
        return self.t.make(64, "sym", symbol) if address is None else self.t.make(64, "at", address)

    def both(self, old, new, registers, why):
        for r in registers:
            check(self.is_same(old.x[r], new.x[r]), f"{why}: {'sp' if r == E else f'x{r}'} differs")
        if old.v != new.v:
            check(all(map(self.is_same, old.v, new.v)), f"{why}: a vector register differs")
        self.quiet(old, new, why)

    def quiet(self, old, new, why):
        check(self.is_same(old.writes, new.writes), f"{why}: what was written differs")
        check(self.is_same(old.reads, new.reads), f"{why}: what was read differs")

    def depth(self, side):
        """How far sp is below where it was at the start, or None where the function takes as much as a value says."""
        base, more = split(self.t, side.x[E])
        return -signed(more, 64) if base == self.start else None

    def is_above(self, side):
        """Whether the last write was to where nothing else writes, if it was to the function's own stack."""
        what = self.t.what[side.writes]
        depth = self.depth(side)
        return what[0] != "write" or what[3] != self.start or depth is None or signed(what[1][0], 64) >= -depth - RED_ZONE

    # Going on. Each gives what happens next, which is one of
    #   ("cut", place)   ("if", condition, there, on)   ("call", target, on)   ("leave", target)   ("return",)   ("trap", word)
    #   ("choose", number, first)
    # A target is ("to", symbol or address) or ("by", term).

    def go_old(self, side, at, first):
        t, words, refers, start, saved = self.t, self.before.words, self.before.refers, self.start, self.saved
        jumps = 0
        while True:
            if at in self.cuts and not first:
                return "cut", at
            first = False
            it = MEANING(words[at])
            kind = it[0]
            if kind < JUMP:
                does(t, side, it, start, saved)
                at += 1
            elif kind == PAGE:
                check(words[at] == 0x90000000 | it[1] and words[at + 1] == 0x91000000 | it[1] * 0x21, "an address of another form")
                side.x[it[1]] = self.address_of(refers[at])
                at += 2
            elif kind == JUMP:
                if at in refers:
                    return "leave", ("to", refers[at])
                at += it[1]
                jumps += 1
            elif kind == CALL:
                return "call", ("to", refers[at]), at + 1
            elif kind in (WHEN, ZERO, BIT):
                what = self.condition(side, it, at)
                if isinstance(what, tuple):
                    return what
                at = what
                jumps += 1
                check(jumps < MOST_JUMPS, "it may go on for ever before")
            elif kind == TRAP:
                return "trap", it[1]
            elif kind == HERE:
                side.x[it[1]] = t.make(64, "code", ("old", at + it[2] // 4))
                check(it[2] % 4 == 0, "an address in the middle of an instruction")
                at += 1
            elif it[1] == 0:
                return "choose", self.chosen(side, side.x[it[2]], "old", at + 1), at + 1
            elif it[1] == 1:
                return "call", ("by", side.x[it[2]]), at + 1
            else:
                check(it[2] == 30, "a return by another register")
                return "return",

    def condition(self, side, it, at, step=1):
        """What comes of it, or only where it goes on, if that is always the same."""
        t, kind = self.t, it[0]
        if kind == WHEN:
            so = t.holds(it[1], side.x[FLAGS])
        else:
            a = t.zero if it[3] == 31 else side.x[it[3]]
            so = t.is_zero(t.low(it[2], a)) if kind == ZERO else t.bit(a, it[2])
            if bool(it[1]) == (kind == ZERO):
                so = so[0], not so[1]  # cbnz and tbz
        way, on, known = at + it[-1] * step, at + step, t.value(so[0])
        if known is None:
            known = self.told(so[0])
        return ("if", so, way, on) if known is None else way if known ^ so[1] else on

    def chosen(self, side, a, name, after):
        """The number that a jump into the jumps behind it is by."""
        what = self.t.what[a]
        table = self.t.make(64, "code", (name, after))
        check(what[0] == "add" and table in what[2:], "a jump to what a register says")
        number = self.t.what[what[3] if what[2] == table else what[2]]
        check(number[0] == "shift" and number[1] == (64, 0, 2), "a jump to what a register says")
        return number[2]

    def go_new(self, side, at, until=None, leaves=False):
        """With `until`, only until that many things were read and written, and then it gives where that is. With `leaves`, a
        jump to where the function begins is one that calls it."""
        t, made, start, saved = self.t, self.made, self.start, self.saved
        been, jumps = set(), 0
        while True:
            if until is not None and side.count >= until:
                check(side.count == until, "two things are one after, and only one of them is before")
                return at
            it = MEANING(made.word(at))
            check(it, f"an instruction that isn't known at {at:#x}")
            kind = it[0]
            if kind < JUMP:
                writes = side.writes
                does(t, side, it, start, saved)
                at += 4
                if kind == MEMORY or kind == ADD:
                    depth = self.depth(side)
                    self.deepest = max(self.deepest, UNKNOWN if depth is None else depth)
                    check(side.writes == writes or self.is_above(side), "it writes to where a signal may")
            elif kind == PAGE:
                side.x[it[1]] = t.make(64, "at", self.page(at, it))
                at += 8
            elif kind == JUMP:
                to = made.goes(at, made.word(at))
                if to == self.address and leaves or not (isinstance(to, int) and self.address <= to < self.end or made.is_part(to)):
                    way = t.what[side.x[30]]
                    if way[0] == "code":  # a call at the end of what was called from here
                        return "call", ("to", to), way[1][1]
                    return "leave", ("to", to)
                check(at not in been, "it goes on for ever only after")
                been.add(at)
                at = to
            elif kind == CALL:
                to = made.goes(at, made.word(at))
                if not made.is_part(to):
                    return "call", ("to", to), at + 4
                side.x[30] = t.make(64, "code", ("new", at + 4))
                at = to
            elif kind in (WHEN, ZERO, BIT):
                what = self.condition(side, it, at, 4)
                if isinstance(what, tuple):
                    return what
                at = what
                jumps += 1
                check(jumps < MOST_JUMPS, "it may go on for ever after")
            elif kind == TRAP:
                return "trap", it[1]
            elif kind == HERE:
                check(it[2] % 4 == 0, "an address in the middle of an instruction")
                side.x[it[1]] = t.make(64, "code", ("new", at + it[2]))
                at += 4
            else:
                a = side.x[it[2]]
                way = t.what[side.x[30]]
                if it[1] == 2:
                    check(it[2] == 30, "a return by another register")
                    if way[0] != "code":
                        return "return",
                    at = way[1][1]  # to where this was called from
                elif it[1] == 1:
                    return "call", ("by", a), at + 4
                elif t.what[a][0] != "add" and way[0] == "code":
                    return "call", ("by", a), way[1][1]
                else:
                    return "choose", self.chosen(side, a, "new", at + 4), at + 4

    def page(self, at, it):
        """The address that the two instructions there take."""
        (place, low), words = self.made.pointed(at), (self.made.word(at), self.made.word(at + 4))
        check(place == low and words == (0x90000000 | it[1], 0x91000000 | it[1] * 0x21), "an address of another form")
        return place

    def stand(self, old, side, at, here):
        """Where it stands as ways meet before, and what the registers hold then: here, or further on as long as nothing is read
        or written. Whether it is the best place matters only for whether this finds that both are the same: it takes the
        first with the fewest differences, and one where several ways meet over another. With `beside` it is as far from where
        the function begins as before."""
        t, made, count = self.t, self.made, side.count
        meets, been, best = made.met(self.address, self.end), set(), None
        those = (*range(9), *range(19, 30), E)
        for steps in range(64):
            if self.beside and at == self.address + 4 * here:
                return at, side, steps > 0
            differ = sum(old.x[r] != side.x[r] for r in those) + sum(a != b for a, b in zip(old.v, side.v))
            it = MEANING(made.word(at))
            if it and it[0] != JUMP or at in been:  # else it stands where that leads to
                if self.again and (here, at, None) in self.places:
                    differ = -1  # where it stood when it came here from elsewhere
                differ = differ, at not in meets and (steps > 0 or self.late)
                if best is None or differ < best[0] or self.late and differ == best[0]:
                    best = differ, at, side.copy(), steps > 0
            check(it, f"an instruction that isn't known at {at:#x}")
            if it[0] == JUMP:
                to = made.goes(at, made.word(at))
                if at in been or not (isinstance(to, int) and self.address <= to < self.end or made.is_part(to)):
                    break
                been.add(at)
                at = to
            elif it[0] == PAGE:
                side.x[it[1]] = t.make(64, "at", self.page(at, it))
                at += 8
            elif it[0] == HERE:
                side.x[it[1]] = t.make(64, "code", ("new", at + it[2]))
                at += 4
            elif it[0] < JUMP:
                does(t, side, it, self.start, self.saved)
                if side.count != count:
                    break
                at += 4
            elif it[0] == CALL and made.is_part(to := made.goes(at, made.word(at))):
                side.x[30] = t.make(64, "code", ("new", at + 4))
                at = to
            elif it == (REGISTER, 2, 30) and t.what[side.x[30]][0] == "code":
                at = t.what[side.x[30]][1][1]
            elif it[0] in (WHEN, ZERO, BIT) and isinstance(to := self.condition(side, it, at, 4), int):
                at = to
            else:
                break
        return best[1:] if best else (at, side, True)

    def run(self, place, old, new):
        """All ways from a place to the next ones."""
        t = self.t
        pending, first = [(place[0], place[1], old, new, 0, False, self.known[place])], True
        while pending:
            here, there, old, new, steps, moved, self.facts = pending.pop()
            self.ways += 1
            check(self.ways < (20_000 if self.loops else 200_000), "too many ways")
            what, first = self.go_old(old, here, first), False
            if what[0] == "cut":
                goes = moved or new.count < old.count
                there = self.go_new(new, there, until=old.count)
                check(isinstance(there, int), f"it is {there} after, where ways meet before")
                self.quiet(old, new, "where ways meet")
                there, new, went = self.stand(old, new, there, what[1])
                self.arrive(place, what[1], there, old, new, goes or went)
                continue
            if what[0] == "if":
                (term, opposite), way, on = what[1:]
                goes, stays = {**self.facts, term: not opposite}, {**self.facts, term: opposite}
                after = new.copy()
                its = self.go_new(after, there)
                if its[0] == "if" and self.is_same(term, its[1][0], True):
                    if place[:2] == (0, self.address) and self.looks(term) and not self.leads:
                        self.asks = -signed(split(t, t.what[t.what[term][2]][2])[1], 64)
                    ways = its[2:] if its[1][1] == opposite else its[:1:-1]
                    goes[its[1][0]], stays[its[1][0]] = not opposite, opposite
                    pending.append((way, ways[0], old.copy(), after.copy(), steps, True, goes))
                    pending.append((on, ways[1], old, after, steps, True, stays))
                    continue
                if self.looks(term) and old.x[E] == self.start:
                    old.x[6] = self.empty  # it was only for this
                # Both ways before have to go on alike. One that ends the process as the stack is full may be missing.
                if self.looks(term) and self.is_leaving(way if opposite else on) == OVERFLOW:
                    self.lost = True
                    pending.append((on if opposite else way, there, old, new, steps, moved, self.facts))
                    continue
                pending.append((way, there, old.copy(), new.copy(), steps, moved, goes))
                pending.append((on, there, old, new, steps, moved, stays))
                continue
            its = self.go_new(new, there, leaves=what[0] == "leave")
            if what[0] == "leave" and its[0] == "call" and what[1][1][:2] == (3, OVERFLOW):
                its = "leave", its[1]  # as this doesn't come back, it isn't known from where in what was called
            check(what[0] == its[0], f"{what} before is {its} after")
            if what[0] == "trap":
                check(what == its, "another trap")
                self.quiet(old, new, "a trap")
            elif what[0] == "return":
                self.both(old, new, (*range(9), *range(19, 32)), "a return")
                self.leaves(old)
            elif what[0] == "choose":
                check(self.is_same(what[1], its[1], True), "another way is chosen")
                r = MEANING(self.before.words[what[2] - 1])[2]
                check(MEANING(self.made.word(its[2] - 4))[2] == r, "a jump by another register")
                old.x[r] = new.x[r] = t.make(64, "table", (steps, what[2]))
                here = t.make(64, "code", ("old", what[2])), t.make(64, "code", ("new", its[2]))
                for r in range(31):  # one may still hold where the table is
                    if (old.x[r], new.x[r]) == here:
                        old.x[r] = new.x[r] = t.make(64, "table", (steps, what[2], "itself"))
                for n in range(self.choices(what[2] - 1)):
                    check(self.made.word(its[2] + 4 * n) >> 26 == 5, "a table is shorter")
                    pending.append((what[2] + n, its[2] + 4 * n, old.copy(), new.copy(), steps, True, self.facts))
            else:
                (how, one), (its_how, two) = what[1], its[1]
                check(how == its_how, "another kind of call")
                ends = how == "to" and one[0] == 3 and one[1] == OVERFLOW
                if how == "to":
                    self.meet(one, two)
                else:
                    check(self.is_same(one, two, True), "another function is called")
                if ends:
                    self.quiet(old, new, "the end")
                    continue
                depth = self.depth(new)
                self.leads.add((two if how == "to" else None, UNKNOWN if depth is None else depth))
                if what[0] == "leave":
                    self.both(old, new, (*GIVEN, *range(19, 32)), "a jump elsewhere")
                    self.leaves(old)
                    continue
                self.both(old, new, (*GIVEN, *range(19, 30), E), "a call")
                steps += 1
                self.spoil(old, new, 30)
                for r in range(9):
                    old.x[r] = new.x[r] = t.make(64, "gives", (steps, r))
                old.v = [t.make(128, "gives", (steps, "v", r)) for r in range(32)]
                new.v = old.v[:]
                old.writes = old.reads = new.writes = new.reads = t.make(0, "since", steps)
                old.count = new.count = 0
                forget(old, self.saved)
                forget(new, self.saved)
                pending.append((what[2], its[2], old, new, steps, True, self.facts))

    def leaves(self, side):
        """What a caller counts on: x19-x30 and sp are as they were."""
        for r in (*KEPT, E):
            check(side.x[r] == self.entry[r], f"it doesn't leave {'sp' if r == E else f'x{r}'} as it was")

    def looks(self, term):
        """Whether this condition is that a place a known way below where sp began is still above the limit, which x27 has."""
        what = self.t.what[term]
        if what[0] != "holds" or what[1] != 5:
            return False
        flags = self.t.what[what[2]]
        return flags[:2] == ("subs", 64) and flags[3] == self.entry[27] and split(self.t, flags[2])[0] == self.start

    def is_leaving(self, at):
        """The routine of the runtime that this goes to at once, if it does."""
        words, refers = self.before.words, self.before.refers
        while at not in refers and MEANING(words[at])[0] in (NOTHING, JUMP):
            at += MEANING(words[at])[1] if MEANING(words[at])[0] == JUMP else 1
        if at in refers and words[at] >> 26 == 5 and refers[at][0] == 3:
            return refers[at][1]


WAYS = [dict(late=late, again=again, loops=loops) for loops, again in ((False, False), (False, True), (True, False)) for late in (False, True)]


def compared(before, made, address, alike):
    """The Function, checked, or Differs. Where what is after stands as ways meet before is a guess, so it tries a few."""
    said = None
    is_as_long = made.after(address) - address == 4 * len(before.words)  # then it may be as it was
    for ways in [dict(beside=True)] * is_as_long + WAYS:
        it = Function(before, made, address, alike, **ways)
        try:
            it.check()
            return it
        except Differs as why:
            said = said or why
    raise said


def met(made, start, end):
    """Where the jumps of a function lead to in it."""
    those = set()
    for at in range(start, end, 4):
        it = MEANING(made.word(at))
        if it and it[0] in (JUMP, WHEN, ZERO, BIT) and at not in made.at:
            those.add(at + 4 * it[-1])
    return those


def is_met(when, flags):
    """Whether the condition holds with these flags: N, Z, C and V as bits from the highest."""
    n, z, c, v = (bool(flags & bit) for bit in (8, 4, 2, 1))
    return (z, c, n, v, c and not z, n == v, n == v and not z)[when]


def flags_from(name, bits, a, b):
    """The flags that adding or subtracting two numbers gives."""
    most = (1 << bits) - 1
    a, b = a & most, b & most
    whole = a + b if name == "adds" else a + (b ^ most) + 1
    r, c = whole & most, whole >> bits
    is_over = signed(a, bits) + (signed(b, bits) if name == "adds" else -signed(b, bits)) != signed(r, bits)
    return (r >> bits - 1) << 3 | (r == 0) << 2 | c << 1 | is_over


EVERY = range(16)
FLAGS_OF = {"subs": [f for f in EVERY if not f & 4 or f == 6]}  # when both are the same, nothing is borrowed or negative


def check(holds, why):
    if not holds:
        raise Differs(why)


KNOWN = {}


def MEANING(word):
    it = KNOWN.get(word, 0)
    if it == 0:
        it = KNOWN[word] = meaning(word)
    return it
