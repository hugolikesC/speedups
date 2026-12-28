"""Ordered replay checks for a trusted interval implementation and candidate."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from random import Random


def _load(name, path):
    spec = spec_from_file_location(name, path)
    obj = module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


class Token:
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on an opaque token")

    __eq__ = __ne__ = __lt__ = __bool__ = __iter__ = __repr__ = forbidden
    __setattr__ = __delattr__ = forbidden


def _same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def _verify(where, result, expected):
    if expected is None:
        valid = result is None
    else:
        valid = (type(result) is tuple and len(result) == 2
                 and type(result[1]) is Token
                 and _same((result[0], result[1].payload), expected))
    if not valid:
        raise AssertionError((where, "expected", expected))


class Replay:
    def __init__(self, base, make, counts, items, width, states, scan, join, empty):
        self.zero = Token(empty)
        args = items, scan, join, self.zero
        kw = dict(width=width, states=states)
        self.items = list(items)
        self.engines = base(*args, **kw), make(base, *args, **kw)
        self.counts = counts
        self.saved = []

    def call(self, op, args, expected=None):
        self.counts[op] += 1
        for name, engine in zip(("original", "candidate"), self.engines):
            where = (name, op, self.counts[op], args if op != "replace" else len(args[0]))
            try:
                result = getattr(engine, op)(*args)
            except Exception as exc:
                raise AssertionError((where, type(exc).__name__)) from exc
            _verify(where, result, expected)
            if expected is not None:
                if (op == "repeat" and args[1] == 0) or (op == "query" and args[0] == args[1]):
                    if result[1] is not self.zero:
                        raise AssertionError((where, "expected the supplied identity"))
                self.saved.append((where, result, expected))

    def replace(self, *edits):
        self.call("replace", (edits,))
        for i, item in edits:
            self.items[i] = item

    def finish(self):
        self.engines = ()
        for where, result, expected in self.saved:
            _verify(("saved", where), result, expected)


def _literal(obj):
    return obj.payload if type(obj) is Token else obj


class Proof(Replay):
    """A print preview emits source position, current ink and typed command."""

    def __init__(self, base, make, counts, items, width, inks):
        def scan(piece, offset, state):
            if type(piece) is not tuple or not piece:
                raise AssertionError("invalid scan piece")
            out = []
            for pos, obj in enumerate(piece, offset):
                value = _literal(obj)
                out.append((pos, state, value))
                if type(value) is int:
                    state = (state + value) % inks
                elif type(value) is bool:
                    state = inks - 1 if value else 0
            return state, Token(tuple(out))

        def join(left, right):
            return Token(left.payload + right.payload)

        self.inks = inks
        super().__init__(base, make, counts, items, width, inks, scan, join, ())

    def read(self, lo, hi, ink=0, repeat=False):
        positions = [lo] * hi if repeat else range(lo, hi)
        log = []
        state = ink
        for pos in positions:
            value = _literal(self.items[pos])
            log.append((pos, state, value))
            if type(value) is bool:
                state = int(value) * (self.inks - 1)
            elif type(value) is int:
                state += value
            state %= self.inks
        self.call("repeat" if repeat else "query", (lo, hi, ink), (state, tuple(log)))


def ordinary(base, make, counts):
    for seed in (1, 2):
        rng = Random(seed)
        palette = (Token(b"A"), Token(b"B"), Token(1), Token(-1), 0, False, 1, True, None)
        items = tuple(rng.choice(palette) for _ in range(91))
        proof = Proof(base, make, counts, items, 7, 6)
        other = Proof(base, make, counts, items, 7, 6)
        for j in range(60):
            i = rng.randrange(91)
            ink = rng.randrange(6)
            if j % 3 == 0:
                proof.replace((i, rng.choice(palette)), (i, rng.choice(palette)))
            proof.read(max(0, i - 13), min(91, i + 19), ink)
            proof.read(i, rng.randrange(24), ink, True)
            if j % 7 == 0:
                other.read(0, 91, ink)
                proof.read(i, i, ink)
            if j % 19 == 0:
                proof.call("clear", ())
        proof.finish()
        other.finish()


def checkpoints(base, make, counts):
    # Degenerate sizes and adjacent pairs include the smallest possible pivot.
    for n, width in ((0, 1), (1, 3), (3, 1), (17, 8)):
        proof = Proof(base, make, counts, (Token(1),) * n, width, 1)
        proof.call("query", (0, 0), (0, ()))
        proof.read(n, n)
        if n:
            proof.call("repeat", (n - 1, 0), (0, ()))
            for k in (0, n - 1):
                proof.read(0, n)
                proof.read(0, n - 1)
                proof.replace((k, True))
                proof.read(0, n - 1)
                proof.read(0, n)
        proof.finish()

    # The midpoint 64 lies inside the same width-13 block as position 63.
    items = tuple(Token((i % 5) - 2) for i in range(149))
    proof = Proof(base, make, counts, items, 13, 1)
    proof.replace()
    for i in (63, 64, 63, 64, 52, 60, 0, 1, 148, 148):
        # Retract into unindexed gaps before cutting off the cached distances.
        for lo, hi in ((1, 127), (4, 126), (17, 99), (48, 81), (56, 72), (0, 16)):
            proof.read(lo, hi)
        proof.replace((i, 0), (i, False))
        proof.read(0, 149)
        proof.read(i, 17, repeat=True)
        proof.replace((i, 0))
        proof.read(0, 149)
        proof.read(i, 17, repeat=True)
        proof.read(1, 127)
        proof.read(0, 16)
    proof.replace((64, 1), (0, True), (64, Token(7)), (148, None))
    proof.read(0, 149)
    proof.replace(*((i, Token(i)) for i in range(0, 149, 13)))
    proof.read(0, 149)
    proof.call("clear", ())
    proof.read(0, 149)
    proof.finish()

    # Probe exactly on and immediately outside each stored endpoint.
    proof = Proof(base, make, counts, items, 13, 1)
    for i in (16, 17, 98, 99):
        proof.read(17, 99)
        proof.read(16, 100)
        proof.replace((i, Token(i)))
        proof.read(17, 99)
        proof.read(16, 100)
    proof.finish()

    # A fixed left portion preserves distinct incoming inks. The 1,088
    # different right endpoints and states exceed both range cache limits.
    proof = Proof(base, make, counts, items, 13, 17)
    for ink in range(17):
        for hi in range(65, 129):
            proof.read(48, hi, ink)
    for ink in (0, 16, 7):
        proof.read(48, 128, ink)
        proof.replace((63, False), (64, Token(1)))
        proof.read(48, 128, ink)
        proof.read(48, 64, ink)
    proof.finish()


def rotations(base, make, counts):
    # A three-colour remapping for each command. Remappings do not commute.
    maps = ((1, 0, 2), (0, 2, 1), (1, 2, 0))
    successor = (1, 2, 3, 4, 5, 2, 5, 6, 8, 10, 9)
    unit = (0, 1, 2)

    def scan(piece, offset, s):
        effect = unit
        for i, item in enumerate(piece, offset):
            change = maps[(item.payload + i + s) % 3]
            effect = tuple(change[c] for c in effect)
            s = successor[s]
        return s, Token(effect)

    def join(a, b):
        return Token(tuple(b.payload[c] for c in a.payload))

    item = Token(1)
    proof = Replay(base, make, counts, (item,) * 131, 5, 11, scan, join, unit)

    def repeat(i, n, s):
        # After two steps each state is on a cycle dividing four. Six
        # applications of any permutation of three colours restore all three.
        steps = n if n < 2 else 2 + (n - 2) % 24
        a, b, c = unit
        q = s
        for _ in range(steps):
            change = maps[(q + i + proof.items[i].payload) % 3]
            a, b, c = change[a], change[b], change[c]
            q = successor[q]
        proof.call("repeat", (i, n, s), (q, (a, b, c)))

    limit = 2**63 - 1
    repeat(0, 4, 0)
    for s in (3, 7, 0, 1, 2, 4, 5, 6, 8, 9, 10):
        for n in (limit, 0, 1, 2, 3, 4, 5, 7, 8, 9, 2**35 + 17):
            repeat(0, n, s)
    for j in range(140):
        repeat(0, 2**40 + 11 * j, 3)
    proof.replace((0, item), (0, Token(0)))
    repeat(0, limit, 3)
    for i in range(1, 131):
        repeat(i, 9, i % 11)
    repeat(0, limit, 3)
    proof.call("clear", ())
    repeat(0, limit, 3)
    proof.finish()


def audit(base, make):
    totals = {op: 0 for op in ("query", "repeat", "replace", "clear")}
    for test in (ordinary, checkpoints, rotations):
        test(base, make, totals)
    print("PASS", sum(totals.values()), "operations per engine", totals)
    print("Valid deterministic calls only. Largest array 149 items, largest state set 17.")


if __name__ == "__main__":
    source = _load("trusted_original", sys.argv[1])
    target = _load("trusted_candidate", sys.argv[2])
    audit(source.Interval, target.make)
