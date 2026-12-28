"""Differential tests for an editable interval evaluator with opaque values."""

from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque object inspected or changed")

    __setattr__ = __delattr__ = __bool__ = __len__ = __iter__ = forbidden
    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden
    __repr__ = __getitem__ = forbidden


# A rotary feeder visits five positions. Each operation completes one job.
def feed(piece, offset, state):
    elapsed = completion_sum = 0
    for position, item in enumerate(piece, offset):
        advance, dwell = item.value
        elapsed += dwell + position + 1 + state
        completion_sum += elapsed
        state = (state + advance) % 5
    return state, Opaque((len(piece), elapsed, completion_sum))


def follow(a, b):
    count, duration, score = a.value
    more, extra, later = b.value
    return Opaque((count + more, duration + extra, score + later + duration * more))


# A document style remains in effect until the next explicit setting.
def style(piece, offset, state):
    winner = None
    for token in piece:
        if token.value is not None:
            winner = token
    return 0, winner


def override(a, b):
    return a if b is None else b


def expected(rows, styles, op, i, j, state=0):
    """Reconstruct from the current plain rows without either engine's callbacks."""
    if styles:
        if op == "repeat":
            return 0, rows[i] if j else None
        for k in range(j - 1, i - 1, -1):
            if rows[k] is not None:
                return 0, rows[k]
        return 0, None

    duration = score = 0
    if op == "query":
        n = j - i
        for k in range(i, j):
            advance, dwell = rows[k]
            cost = 1 + k + state + dwell
            duration += cost
            score += (j - k) * cost
            state = (state + advance) % 5
    else:
        # Occurrences r, r+5, ... have identical dwell, even for a stationary
        # feeder. Their multiplicities in the completion sum decrease by five.
        n = j
        advance, dwell = rows[i]
        for r in range(min(n, 5)):
            copies = 1 + (n - r - 1) // 5
            cost = 1 + i + dwell + (state + r * advance) % 5
            duration += copies * cost
            score += (copies * (n - r) - 5 * copies * (copies - 1) // 2) * cost
        state = (state + n * advance) % 5
    return state, (n, duration, score)


def matches(reply, want):
    if want is None:
        return reply is None
    if type(reply) is not tuple or len(reply) != 2:
        return False
    state, value = reply
    if type(state) is not int or state != want[0]:
        return False
    if want[1] is None:
        return value is None
    if type(value) is not Opaque or type(value.value) is not type(want[1]):
        return False
    if type(want[1]) is tuple and any(type(x) is not int for x in value.value):
        return False
    return value.value == want[1]


class Audit:
    def __init__(self, base, make, name, data, width, styles=False):
        self.name, self.styles = name, styles
        self.model = list(data)
        self.items = tuple(Opaque(x) for x in data)
        self.original = tuple(data)
        args = (self.items, style, override, None) if styles else (
            self.items, feed, follow, Opaque((0, 0, 0)))
        options = dict(width=width, states=1 if styles else 5)
        self.engines = (("original", base(*args, **options)),
                        ("candidate", make(base, *args, **options)))
        self.saved = []
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)

    def call(self, op, *args):
        self.counts[op] += 1
        number = sum(self.counts.values())
        if op == "replace":
            for pos, item in args[0]:
                self.model[pos] = item.value
            want = None
        elif op == "clear":
            want = None
        else:
            want = expected(self.model, self.styles, op, *args)
        for name, engine in self.engines:
            where = f"{self.name} operation {number} ({op}), {name}"
            try:
                result = getattr(engine, op)(*args)
            except Exception as error:
                raise AssertionError(f"{where} raised {type(error).__name__}") from error
            if not matches(result, want):
                raise AssertionError(f"{where} expected {want!r}, wrong type or value")
            if want is not None:
                self.saved.append((where, result, want))

    def finish(self):
        self.engines = ()
        for where, result, want in self.saved:
            if not matches(result, want):
                raise AssertionError(f"{where} retained reply changed")
        assert tuple(item.value for item in self.items) == self.original
        print(self.name, self.counts, "per engine,", len(self.saved), "retained replies")


def ordinary(base, make):
    data = [(1 + i % 4, 2 + (i * 7) % 11) for i in range(61)]
    audit = Audit(base, make, "feeder", data, 6)
    call = audit.call
    lengths = (0, 1, 15, 16, 17, 31, 32, 33, 45, 63, 64, 65)
    for i in range(24):
        s = i % 5
        p = (11 * i + 3) % 61
        n = lengths[i % len(lengths)]
        call("query", 0, 61, s)
        call("query", i, i + 11 + (i % 3), s)
        call("repeat", p, n, s)
        call("repeat", p, n, (s + 2) % 5)
        call("repeat", p, n, s)
        call("replace", ((p, Opaque((0, 5))), (p, Opaque((i % 5, 13 + i)))))
        call("repeat", p, n, s)
        call("query", 0, 61, s)
        if i % 6 == 0:
            call("clear")
            call("query", p, p, s)
    audit.finish()


def masked_edits(base, make):
    # Remove later overrides to expose edits once masked by an unchanged parent.
    blockers = (72, 68, 63, 55, 47, 31, 15, 7)
    data = [None] * 73
    for i in blockers:
        data[i] = 0
    audit = Audit(base, make, "overrides", data, 4, True)
    call = audit.call
    blank = Opaque(None)
    call("query", 0, 73)
    call("replace", ((0, Opaque(2)),))
    call("query", 0, 73)
    for i in blockers:
        p = i - (1 if i >= 68 else 4)
        call("query", 1, 70)
        call("query", 2, 71)
        call("repeat", p, 19)
        call("replace", ((p, Opaque(9)), (p, Opaque(i))))
        call("query", 0, 73)
        call("query", 2, 71)
        call("repeat", p, 19)
        call("replace", ((0, Opaque(i + 1)),))
        call("replace", ((i, blank), (1, Opaque(i + 2))))
        call("query", 0, 73)
        call("replace", ((p, blank),))
        call("query", 0, 73)
    call("replace", ())
    call("replace", tuple((1, Opaque(i)) for i in range(19)))
    call("query", 0, 73)
    call("repeat", 1, 19)
    call("clear")
    call("query", 0, 73)
    audit.finish()


def retirements(base, make):
    # Populate every dyadic split on a proper subrange, then revisit it.
    audit = Audit(base, make, "split pressure",
                  [i if i % 5 == 0 else None for i in range(513)], 1, True)
    call = audit.call
    call("query", 1, 512)
    for width in (512, 256, 128, 64, 32, 16, 8, 4, 2):
        for i in range(0, 512, width):
            call("query", i, i + width)
    call("query", 1, 512)
    call("replace", ((510, Opaque(None)),))
    call("query", 1, 512)
    audit.finish()

    # Many retired lanes at one position, while another position survives.
    audit = Audit(base, make, "repeat pressure", [(1, 8)] * 29, 3)
    call = audit.call
    longest = (1 << 63) - 1
    call("repeat", 2, longest, 4)
    for i in range(60):
        call("repeat", 18, longest, i % 5)
        call("replace", ((18, Opaque((1 + i % 4, i + 10))),))
        call("repeat", 2, longest, 4)
    call("repeat", 18, 1 << 62, 3)
    audit.finish()


def main(interval_path, candidate_path):
    def load(name, path):
        spec = spec_from_file_location(name, path)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    base = load("source_interval", interval_path).Interval
    make = load("examined_interval", candidate_path).make
    ordinary(base, make)
    masked_edits(base, make)
    retirements(base, make)
    print("PASS")


if __name__ == "__main__":
    main(*sys.argv[1:])
