"""Differential tests and work counts. Run with python3 -B check.py."""
from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate, product
from pathlib import Path


def load_trial():
    spec = spec_from_file_location("standalone_trial", Path(__file__).with_name("trial.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


trial = load_trial()


def portable(x, depth=0):
    if type(x) is tuple:
        assert depth < 12
        for item in x:
            portable(item, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert x is None or type(x) in (bool, bytes)


def length(line):
    total = column = 0
    for char in line:
        step = 8 - column % 8 if char == "\t" else 1
        total += step
        column = 0 if char in "\r\n" else column + step
    return total


def valid(kind, value):
    if kind == "board":
        return max(map(length, value), default=0) <= 56
    if kind == "stock":
        opening, changes = value
        return min(accumulate(changes, initial=opening)) >= 0
    if kind == "ink":
        return len(value.replace(b"#", b"")) * 4 >= len(value)
    assert kind == "label"
    return len(value) != 0


def oracle(payload):
    kind, initial, edits = payload
    flags = [valid(kind, x) for x in initial]
    result = [all(flags)]
    visits = len(flags) if result[-1] else flags.index(False) + 1
    for k, value in edits:
        assert type(k) is int and 0 <= k < len(flags)
        flags[k] = valid(kind, value)
        result.append(all(flags))
        visits += len(flags) if result[-1] else flags.index(False) + 1
    return tuple(result), visits


def restart(ok, initial, edits):
    """Extra control. Remember a failure but scan the rest after a repair."""
    state = list(initial)
    blocked = next((k for k, item in enumerate(state) if not ok(item)), None)
    answers = [blocked is None]
    for k, item in edits:
        state[k] = item
        if blocked is None:
            if not ok(item):
                blocked = k
        elif k == blocked and ok(item):
            blocked = next((j for j, x in enumerate(state) if j != k and not ok(x)), None)
        answers.append(blocked is None)
    return tuple(answers)


class Pending(dict):
    writes = pops = overwritten = peak = 0

    def load(self, pairs):
        for key, value in pairs:
            self[key] = value
        return self

    def __setitem__(self, key, value):
        self.writes += 1
        self.overwritten += key in self
        super().__setitem__(key, value)
        self.peak = max(self.peak, len(self))

    def popitem(self):
        self.pops += 1
        return super().popitem()


def work(payload, expected):
    # Name versions by arrival number to distinguish even identical objects.
    kind, initial, edits = payload
    n = len(initial)
    values = initial + tuple(value for k, value in edits)
    changes = tuple((k, j) for j, (k, value) in enumerate(edits, n))
    owner = tuple(range(n)) + tuple(k for k, value in edits)
    live = list(range(n))
    checked = []

    def incoming():
        for k, j in changes:
            live[k] = j
            yield k, j

    def ok(j):
        assert live[owner[j]] == j
        checked.append(j)
        return trial._RULES[kind](values[j])

    assert restart(ok, range(n), incoming()) == expected
    restarted = len(checked)
    checked.clear()
    live[:] = range(n)
    pending = Pending()
    replay = trial.validate_updates(ok, range(n), incoming(), make_pending=pending.load)
    assert replay == expected
    assert len(set(checked)) == len(checked) <= len(values)
    assert pending.peak <= max(0, n - 1)
    assert pending.writes - pending.pops == pending.overwritten + len(pending)
    assert len(values) - len(checked) == pending.overwritten + len(pending)
    if expected[-1]:
        assert not pending
    return restarted, len(values), len(checked), pending.writes, pending.pops, pending.peak


def verify(payload):
    expected, visits = oracle(payload)
    for run in (trial.optimized, trial.direct, trial.strong):
        saved = run(payload)
        assert type(saved) is tuple and all(type(x) is bool for x in saved)
        assert saved == expected
    return expected, visits


def extra():
    edges = {
        "board": ((), ("x" * 56,), ("\t" * 7 + "x",), ("x\t",), ("x" * 57,)),
        "stock": ((0, ()), (2, (-2, 1)), (1, (-2, 4)), (4, (-1, 0)), (-1, (5,))),
        "ink": (b"", b"###.", b"####", b"..", b"#"),
        "label": ("X", "0", "", " ", ""),
    }
    for kind, (a, b, c, d, e) in edges.items():
        verify((kind, (), ()))
        verify((kind, (a,), ()))
        edits = ((1, c), (2, b), (1, a), (0, e), (0, a), (1, c), (0, e), (1, d), (0, b))
        for stop in range(len(edits) + 1):
            p = kind, (c, a, e), edits[:stop]
            answer, _ = verify(p)
            work(p, answer)

    # One episode without repeats retires deferral. A later burst of rewrites
    # can no longer benefit, but every intermediate answer must remain exact.
    change = (0, ""), (1, "b"), (0, "again"), (0, "")
    burst = tuple((1, str(i)) for i in range(10)) + ((0, "ok"),)
    p = "label", ("A", "B"), change + burst
    expected, _ = verify(p)
    assert work(p, expected)[1:] == (17, 17, 1, 1, 1)
    q = "label", ("A", "B"), change[-1:] + burst
    expected, _ = verify(q)
    assert work(q, expected)[1:] == (14, 5, 10, 1, 1)

    total = 0
    for n in range(1, 4):
        symbols = ("", "Y")
        events = tuple(product(range(n), symbols))
        for initial in product(symbols, repeat=n):
            for edits in product(events, repeat=4):
                p = "label", initial, edits
                answer, _ = verify(p)
                work(p, answer)
                total += 1
    return total


def main():
    names = trial.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    old = []
    print("seed case bytes answers yes direct restart strong optimized writes pops peak")
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for case, p in cases.items():
            portable(p)
            size = len(repr(p))
            assert size < 1 << 20
            expected, visits = verify(p)
            assert expected[-1] and 0 < sum(expected) < len(expected)
            assert len(repr(expected)) < 1 << 20
            print(seed, case, size, len(expected), sum(expected), visits, *work(p, expected))
            for run in (trial.direct, trial.strong, trial.optimized):
                old.append((run(p), expected))
        if seed == 1:
            first = cases
        else:
            assert all(first[k] != cases[k] for k in cases)
    print("exhaustive scripts", extra())
    assert all(saved == expected for saved, expected in old)
    print("all ordered replies preserved")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for verification.")
    main()
