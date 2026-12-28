"""Checked inputs only. Pass the reference and candidate module paths, in order."""

from importlib.util import module_from_spec, spec_from_file_location
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("data",)

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def forbidden(self, *args):
        raise AssertionError("opaque value used outside the callback contract")

    __setattr__ = __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __hash__ = __bool__ = __iter__ = __getitem__ = __len__ = forbidden


def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(actual) is tuple:
        return len(actual) == len(expected) and all(map(same, actual, expected))
    return actual == expected


def verify(result, expected, where):
    if expected is None:
        if result is not None:
            raise AssertionError(f"{where} expected None")
        return
    if type(result) is not tuple or len(result) != 2 or type(result[1]) is not Opaque:
        raise AssertionError(f"{where} invalid answer shape")
    actual = result[0], result[1].data
    if not same(actual, expected):
        raise AssertionError(f"{where} expected {expected!r}, received {actual!r}")


class Audit:
    def __init__(self, base, make):
        self.base, self.make = base, make
        self.count = dict(query=0, repeat=0, replace=0, clear=0)
        self.saved = []

    def open(self, items, scan, join, identity, states, width):
        self.states = states
        self.identity = Opaque(identity)
        args = (items, scan, join, self.identity)
        self.engines = (self.base(*args, width=width, states=states),
                        self.make(self.base, *args, width=width, states=states))

    def call(self, method, args, expected):
        self.count[method] += 1
        for who, engine in zip(("reference", "candidate"), self.engines):
            where = f"{who} states={self.states} {method} #{self.count[method]}"
            if method in ("query", "repeat"):
                where += f" {args}"
            try:
                result = getattr(engine, method)(*args)
            except Exception as exc:
                raise AssertionError(f"{where} raised {type(exc).__name__}") from exc
            verify(result, expected, where)
            if expected is not None:
                empty = args[0] == args[1] if method == "query" else args[1] == 0
                if empty and result[1] is not self.identity:
                    raise AssertionError(f"{where} did not return the supplied identity")
                self.saved.append((result, expected, where))

    def finish(self, name):
        del self.engines
        for result, expected, where in self.saved:
            verify(result, expected, where + " after later operations")
        print(name, self.count, "saved answers checked", len(self.saved))


def layout(audit):
    # A printer advances by glyph widths, with zero indicating a carriage return.
    # The contribution is the complete ordered placement log.
    for columns in (1, 8, 9):
        widths = [1 + (i % 4 == 3) for i in range(67)]
        items = list(map(Opaque, widths))

        def scan(piece, offset, state, columns=columns):
            if type(piece) is not tuple or not piece or type(offset) is not int or type(state) is not int:
                raise AssertionError("invalid scan arguments")
            log = []
            for pos, glyph in enumerate(piece, offset):
                w = glyph.data
                log.append((pos, state, w, state + w >= columns))
                state = (state + w) % columns if w else 0
            return state, Opaque(tuple(log))

        def join(left, right):
            return Opaque(left.data + right.data)

        audit.open(tuple(items), scan, join, (), columns, 5)

        def read(method, a, b, state=0):
            at, log = state, []
            positions = range(a, b) if method == "query" else (a,) * b
            for pos in positions:
                w = widths[pos]
                lines, after = divmod(at + w, columns)
                log.append((pos, at, w, bool(lines)))
                at = after if w else 0
            audit.call(method, (a, b, state), (at, tuple(log)))

        def edit(changes):
            batch = []
            for pos, width in changes:
                if widths[pos] != width:
                    items[pos] = Opaque(width)
                widths[pos] = width
                batch.append((pos, items[pos]))
            audit.call("replace", (tuple(batch),), None)

        # Fill the root, then stress just its left child with other start states.
        read("query", 5, 55)
        read("query", 0, 67)
        for q in range(1, columns):
            read("query", 0, 40, q)
        read("repeat", 3, 27, columns - 1)
        edit(((3, 0), (3, 1), (3, 1)))
        read("query", 0, 67)
        read("repeat", 3, 27, columns - 1)

        # Both extension directions, a different incoming state and a clipped leaf.
        for lo, hi, q in ((17, 42, 0), (17, 47, 0), (13, 47, 0),
                          (13, 50, columns - 1), (13, 55, columns - 1),
                          (3, 67, 0), (67, 67, columns - 1)):
            read("query", lo, hi, q)
        edit(((66, 0),))
        read("query", 3, 67)
        read("query", 0, 67)
        edit(())
        read("repeat", 66, 0)
        read("repeat", 66, 7, columns - 1)
        audit.call("clear", (), None)
        for hi in range(9, 68):
            read("query", 0, hi)
        for lo in range(1, 12):
            read("query", lo, 67)
        edit(tuple((i, 0) for i in range(0, 67, 5)))
        read("query", 1, 67)
        read("query", 2, 64)
        read("query", 4, 5)
    audit.finish("layout")


def measure(piece, offset, state):
    # A rotary feed counts down in strides until it joins a repeating phase.
    if type(piece) is not tuple or not piece or type(offset) is not int or type(state) is not int:
        raise AssertionError("invalid scan arguments")
    mass = moment = 0
    for i, action in enumerate(piece):
        p = action.data
        amount = 1 + offset + i + state
        mass += amount
        moment += (i + 1) * amount
        state = state - p if state >= p else (state + 1) % p
    return state, Opaque((len(piece), mass, moment))


def combine(left, right):
    n, a, u = left.data
    m, b, v = right.data
    return Opaque((n + m, a + b, u + v + n * b))


def expected_run(pos, n, start, p):
    # Independent arithmetic oracle. Group equal phase weights by residue
    # and sum their one-based occurrence positions as an arithmetic series.
    lead = min(n, start // p)
    mass = moment = 0
    for i in range(lead):
        amount = pos + 1 + start - i * p
        mass += amount
        moment += (i + 1) * amount
    phase = start - lead * p
    remaining = n - lead
    for j in range(min(remaining, p)):
        copies = 1 + (remaining - 1 - j) // p
        positions = copies * (lead + j + 1) + p * copies * (copies - 1) // 2
        amount = pos + 1 + (phase + j) % p
        mass += copies * amount
        moment += positions * amount
    end = (phase + remaining) % p if remaining else phase
    return end, (n, mass, moment)


def rotations(audit):
    maximum = (1 << 63) - 1
    for states in (128, 129):
        audit.open((Opaque(5),) * 34, measure, combine, (0, 0, 0), states, 3)

        def run(pos, n, start, p=5):
            audit.call("repeat", (pos, n, start), expected_run(pos, n, start, p))

        # Warm binary jumps before discovering a cycle from a transient.
        for n in (0, 1, 7, states - 1, states, states + 1, maximum):
            run(0, n, states - 1)
        # Enter an existing route away from its anchor, then stop on either side.
        for start in (states - 2, states - 7, 0, 1, 2, 3, 4):
            for n in (maximum, 1, 2, 4, 5, 6, 23, 24, 25, 26, 27, 28, 29):
                run(0, n, start)
        for bit in range(2, 22):
            run(0, 5 * ((1 << bit) + 3), 0)
        # The same item at different offsets must not share its contribution.
        for pos in range(1, 34):
            run(pos, 1, 3)
        run(0, maximum, 2)
        audit.call("replace", (((0, Opaque(7)), (0, Opaque(3))),), None)
        run(0, maximum, states - 1, 3)
        run(1, maximum, 1)
        audit.call("clear", (), None)
        run(0, 2**48 + 1, 1, 3)
    audit.finish("rotations")


def main(base_path, candidate_path):
    base = load("interval_reference", base_path).Interval
    make = load("evaluated_module", candidate_path).make
    layout(Audit(base, make))
    rotations(Audit(base, make))
    print("PASS for these valid histories. No invalid-input or resource tests.")


if __name__ == "__main__":
    main(*sys.argv[1:])
