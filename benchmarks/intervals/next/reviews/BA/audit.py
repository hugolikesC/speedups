"""Differential checks for trusted interval and candidate modules."""
from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


CAPACITY = 17
MAX_COUNT = (1 << 63) - 1


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    """Both line items and contributions are immutable and unhashable."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value compared, mutated or truth-tested")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden
    __setattr__ = __delattr__ = __bool__ = forbidden


def callbacks(mode):
    def scan(piece, offset, state):
        if type(piece) is not tuple or not piece or type(offset) is not int:
            raise AssertionError("invalid piece or offset")
        if type(state) is not int or not 0 <= state < states:
            raise AssertionError("invalid incoming state")
        rows = []
        breaks = moment = positions = 0
        for j, item in enumerate(piece):
            sku, units = item.value
            if mode == "picks":
                rows.append((offset + j, sku, units))
                continue
            before = state
            state += units
            opened = state > CAPACITY
            if opened:
                state = units
                breaks += 1
                moment += j
            positions += offset + j
            if mode == "cartons":
                rows.append((offset + j, sku, units, before, opened, state))
        result = (len(piece), breaks, moment, positions) if compact else tuple(rows)
        return state, Opaque(result)

    def join(a, b):
        if not compact:
            return Opaque(a.value + b.value)
        n, k, m, x = a.value
        r, h, t, y = b.value
        return Opaque((n + r, k + h, m + t + n * h, x + y))

    compact = mode == "totals"
    states = 1 if mode == "picks" else CAPACITY + 1
    return scan, join, Opaque((0, 0, 0, 0) if compact else ()), states


def expected(lines, mode, op, args):
    """Literal visit order for small replies. Use box arithmetic for large runs."""
    if op == "replace":
        for i, line in args[0]:
            lines[i] = line
        return None
    if op == "clear":
        return None
    i, end = args[:2]
    used = args[2] if len(args) > 2 else 0
    if op == "repeat" and mode == "totals":
        units = lines[i][1]
        fit = (CAPACITY - used) // units
        if end <= fit:
            return used + end * units, (end, 0, 0, i * end)
        per_box = CAPACITY // units
        full, last = divmod(end - fit - 1, per_box)
        breaks = full + 1
        moment = breaks * fit + per_box * full * breaks // 2
        return (last + 1) * units, (end, breaks, moment, i * end)

    visits = range(i, end) if op == "query" else (i,) * end
    rows, starts = [], []
    free = CAPACITY - used
    for step, pos in enumerate(visits):
        sku, units = lines[pos]
        if mode == "picks":
            rows.append((pos, sku, units))
            continue
        before = CAPACITY - free
        opening = units > free
        if opening:
            starts.append(step)
            free = CAPACITY
        free -= units
        rows.append((pos, sku, units, before, opening, CAPACITY - free))
    if mode == "totals":
        return CAPACITY - free, (len(visits), len(starts), sum(starts), sum(visits))
    return CAPACITY - free, tuple(rows)


def exact(actual, want):
    if type(actual) is not type(want):
        return False
    if type(want) is tuple:
        return len(actual) == len(want) and all(exact(a, b) for a, b in zip(actual, want))
    return actual == want


def verify(reply, want, identity, empty, where):
    if want is None:
        if reply is not None:
            raise AssertionError(f"{where} mutator should return None")
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
        raise AssertionError(f"{where} invalid reply shape or type")
    if empty and reply[1] is not identity:
        raise AssertionError(f"{where} missing supplied identity")
    got = reply[0], reply[1].value
    if not exact(got, want):
        raise AssertionError(f"{where} expected {want!r}, got {got!r}")


class Stream:
    def __init__(self, modules, label, mode, n, width):
        original, candidate = modules
        self.label = label
        self.mode = mode
        self.lines = [(100 + i % 11, 1 + (i * 7 + 2) % 17) for i in range(n)]
        self.original = tuple(self.lines)
        self.items = tuple(map(Opaque, self.lines))
        scan, join, self.identity, states = callbacks(mode)
        args = self.items, scan, join, self.identity
        self.engines = (
            ("original", original.Interval(*args, width=width, states=states)),
            ("candidate", candidate.make(original.Interval, *args, width=width, states=states)),
        )
        self.saved = []
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)

    def __call__(self, op, *args):
        self.counts[op] += 1
        step = sum(self.counts.values())
        want = expected(self.lines, self.mode, op, args)
        empty = (op == "query" and args[0] == args[1]) or (op == "repeat" and not args[1])
        boxed = args
        if op == "replace":
            boxed = (tuple((p, Opaque(line)) for p, line in args[0]),)
        for name, engine in self.engines:
            where = f"{self.label} {name} operation {step} {op}{args!r}"
            try:
                reply = getattr(engine, op)(*boxed)
            except Exception as exc:
                raise AssertionError(f"{where} raised {exc!r}") from exc
            verify(reply, want, self.identity, empty, where)
            if want is not None:
                self.saved.append((reply, want, empty, where))

    def finish(self):
        self.engines = ()
        for reply, want, empty, where in self.saved:
            verify(reply, want, self.identity, empty, "saved " + where)
        if not exact(tuple(item.value for item in self.items), self.original):
            raise AssertionError("changed starting sequence")
        print(self.label, *[f"{k}={v}" for k, v in self.counts.items()],
              f"saved={len(self.saved)}")
        return sum(self.counts.values()), len(self.saved)


def ordinary(modules):
    run = Stream(modules, "dispatch", "cartons", 72, 8)
    for batch in range(20):
        start = 9 * (batch % 6)
        used = (5 * batch) % 18
        run("query", start, start + 9, used)
        run("query", start, start + 18, used)
        run("repeat", start + 3, batch + 1, used)
        if batch % 3 == 0:
            run("replace", ((start + 3, (120, batch % 9 + 1)),))
        run("query", start, start + 18, used)
        run("query", start, start + 9)
        if batch % 5 == 4:
            run("clear")
    run("query", 0, 72)
    return run.finish()


def repairs(modules, mode):
    run = Stream(modules, "repair-" + mode, mode, 55, 4)
    q = 0 if mode == "picks" else 5
    run("query", 0, 55, q)
    run("replace", ((24, (150, 3)),))
    run("query", 2, 51, q)
    # Repeating the edit bounds allows the repaired middle to shrink to one line.
    for sku, units in enumerate((1, 8, 9, 17, 17, 6), 200):
        run("replace", ((24, (999, 4)), (24, (sku, units))))
        run("repeat", 24, 14, q)
        run("query", 24, 24, q)
        run("query", 2, 51, q)
    # Leave the middle. Both clipped edge blocks belong to a 13-leaf span.
    rounds = ((2,), (50,), (1,), (51,), (1, 51), (2, 50), (7, 44, 17),
              (50,), (2, 8, 12, 16, 21, 26, 30), (24,), (24,))
    for turn, positions in enumerate(rounds):
        for i in positions:
            run("replace", ((i, (300 + turn, 1 + (i + turn) % 11)),))
            run("repeat", i, 5, q)
        run("query", 2, 51, q)
        run("query", 2, 51, q)
    run("query", 2, 55, q)
    run("query", 0, 55, q)
    # Distinct ranges cross a common cut and exceed the recent-answer limit.
    for left in range(16):
        for right in range(38, 56):
            run("query", left, right, (q + right) % 18 if q else 0)
    for start in (0, 7, 16, 21, 35, 46):
        for size in (9, 8, 7, 9):
            run("query", start, start + size, q)
    run("replace", ((31, (887, 14)),))
    run("query", 0, 55, q)
    run("query", 3, 49, q)
    run("replace", ((32, (888, 16)), (3, (890, 1))))
    run("clear")
    run("query", 2, 51, q)
    run("query", 0, 55, q)
    return run.finish()


def rotations(modules):
    run = Stream(modules, "carton-totals", "totals", 131, 3)
    run("replace", ((7, (120, 3)),))
    for q in range(18):
        for n in (MAX_COUNT, 0, 1, 2, 4, 5, 6, 9, 10, 11, MAX_COUNT - 1):
            run("repeat", 7, n, q)
    for n in range(20, 45):
        run("repeat", 7, n * 5 + 1, 6)
    run("query", 5, 131, 6)
    run("replace", ((7, (121, 1)), (7, (122, 8))))
    run("repeat", 7, MAX_COUNT, 6)
    run("query", 5, 131, 6)
    for i in range(131):
        run("repeat", i, 31, i % 18)
    run("repeat", 7, MAX_COUNT, 6)
    run("clear")
    run("repeat", 7, MAX_COUNT, 6)
    return run.finish()


def main(base_path, candidate_path):
    modules = load("base", base_path), load("target", candidate_path)
    empty = Stream(modules, "empty", "cartons", 0, 1)
    empty("query", 0, 0, 17)
    empty("replace", ())
    empty("clear")
    empty("query", 0, 0)
    cases = [empty.finish(), ordinary(modules), repairs(modules, "picks"),
             repairs(modules, "cartons"), rotations(modules)]
    print(f"PASS {sum(n for n, _ in cases)} operations per engine, "
          f"{sum(k for _, k in cases)} saved replies rechecked across both engines. "
          "Bounded synthetic inputs only.")


if __name__ == "__main__":
    if len(argv) != 3:
        raise SystemExit("usage: audit.py interval.py candidate.py")
    main(argv[1], argv[2])
