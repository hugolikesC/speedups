"""Independent checks of readiness histories and the cost of failed witnesses."""

import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def passes(kind, part):
    if kind == "roster":
        ordered = sorted(part)
        return all(a != b for a, b in zip(ordered, ordered[1:]))
    if kind == "pages":
        return all(32 <= ord(c) <= 126 for c in part)
    if kind == "audio":
        return all(-32768 <= sample <= 32767 for sample in part)
    raise ValueError(kind)


def reference(payload):
    kind, initial, edits = payload
    current = list(initial)
    result = []
    for t in range(len(edits) + 1):
        if t:
            slot, part = edits[t - 1]
            current[slot] = part
        result.append(all(passes(kind, part) for part in current))
    return tuple(result)


def two_pass(test, initial, edits):
    """Use the union of short failures to skip fully covered long versions."""
    if not initial:
        return (True,)
    total = sum(map(len, initial)) + sum(len(v) for _, v in edits)
    cutoff = total // (len(initial) + len(edits))
    stop = len(edits) + 1
    delta = [0] * (stop + 1)
    pending = []

    def close(start, end, part):
        if len(part) > cutoff:
            pending.append((start, end, part))
        elif not test(part):
            delta[start] += 1
            delta[end] -= 1

    current = [(0, part) for part in initial]
    for time, (slot, part) in enumerate(edits, 1):
        start, old = current[slot]
        close(start, time, old)
        current[slot] = (time, part)
    for start, part in current:
        close(start, stop, part)

    # free[t] counts snapshots before t with no known short failure.
    free = [0]
    active = 0
    for time in range(stop):
        active += delta[time]
        free.append(free[-1] + (active == 0))
    for start, end, part in pending:
        if free[start] != free[end] and not test(part):
            delta[start] += 1
            delta[end] -= 1

    active = 0
    result = []
    for time in range(stop):
        active += delta[time]
        result.append(active == 0)
    return tuple(result)


def verify(name, expected, got):
    if (type(got) is not tuple or any(type(x) is not bool for x in got)
            or got != expected):
        raise AssertionError((name, "mismatch", expected, got))


def histories():
    values = ((), (7, 7))
    moves = tuple(product(range(3), values))
    for initial in product(values, repeat=3):
        for count in range(5):
            for edits in product(moves, repeat=count):
                yield "roster", initial, edits


def boundary_cases():
    for kind in ("roster", "pages", "audio"):
        yield kind, (), ()
    yield "pages", ("",), tuple((0, chr(c)) for c in range(128))
    yield "roster", ((),), ((0, (0, -1, 0)), (0, ()), (0, (-1, 1)))
    yield "audio", ((0,),), tuple((0, (x,)) for x in
                                  (-32769, -32768, 32767, 32768, 0))
    for length in (32, 33):
        good = "a" * length
        bad = good[:-1] + "\x7f"
        yield "pages", (good, ""), (
            (0, bad), (1, "z" * 400), (1, "a\tb"), (0, ""), (1, good))
    yield "audio", ((-32768, 32767), (-32769,), (0,)), (
        (1, (32768,)), (0, (32769,)), (1, (-1,)), (2, (1,)), (0, (0,)))
    # Many overwritten versions per slot in one rewind, with a prefix and suffix.
    burst = tuple((1 + i % 2, (i, i) if i % 3 else (i,)) for i in range(31))
    yield "roster", ((0,), (1,), (2,)), (
        ((1, (3,)), (0, (4, 4))) + burst + ((1, (5,)), (2, (6,)), (0, (7,))))


def backwards(payload):
    kind, initial, edits = payload
    current = list(initial)
    undo = []
    for i, v in edits:
        undo.append((i, current[i]))
        current[i] = v
    return kind, tuple(current), tuple(reversed(undo))


def repeated(payload):
    kind, initial, edits = payload
    return kind, initial, tuple(edit for edit in edits for _ in range(2))


def overlapping(cycles, length):
    """True between cycles. Every failing version survives two snapshots."""
    edits = []
    for i in range(cycles):
        base = 10 + (length + 10) * i
        long = tuple(range(base, base + length - 1)) + (base,)
        p = base + length
        edits.extend(((1, (p, p)), (0, long), (1, (p + 1, p + 1)),
                      (0, (p + 2, p + 2)), (1, (p + 3,)), (0, (p + 4,))))
    return "roster", ((1,), (2,)), tuple(edits)


def count_checks(payload, expected, original, proposal):
    """Count elements supplied to set construction, without modifying either module."""
    kind, initial, edits = payload
    assert kind == "roster" and len(initial) >= 2 and edits
    results = {}
    for name, method, rule in (
        ("direct", original._rescan, original._rule(kind)),
        ("deferred", original._deferred, original._rule(kind)),
        ("reverse", proposal._cover, proposal._roster),
        ("two_pass", two_pass, proposal._roster),
    ):
        tests = failures = elements = largest_set = 0

        def observe(part):
            nonlocal tests, failures, elements, largest_set
            tests += 1
            elements += len(part)
            good = rule(part)
            # In the counted families each bad roster has exactly one
            # duplicate. Infer cardinality without constructing another set.
            largest_set = max(largest_set, len(part) - int(not good))
            failures += not good
            return good

        verify(name, expected, method(observe, initial, edits))
        results[name] = tests, failures, elements, largest_set
    return results


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Supply trial.py and improved.py in order")
    original = load("original", sys.argv[1])
    proposal = load("proposal", sys.argv[2])
    saved = []

    def compare(payload):
        expected = reference(payload)
        kind, initial, edits = payload
        replies = (
            ("direct", original.direct(payload)),
            ("improved", proposal.improved(payload)),
            ("deferred", original.optimized(payload)),
            ("two_pass", two_pass(original._rule(kind), initial, edits)),
        )
        for name, got in replies:
            try:
                verify(name, expected, got)
            except AssertionError:
                print("failing payload", payload)
                raise
        saved.append((expected, replies))
        return expected

    for payload in histories():
        compare(payload)
    print("exhaustive three-slot histories", len(saved))
    for payload in boundary_cases():
        expected = compare(payload)
        verify("undo", expected[::-1], compare(backwards(payload)))
        doubled = expected[:1] + tuple(x for x in expected[1:] for _ in range(2))
        verify("rewrite", doubled, compare(repeated(payload)))

    print("counts per method (tests, failures, roster entries, largest set)")
    cycles = 8
    for length in (8, 64, 512, 4096):
        payload = overlapping(cycles, length)
        expected = compare(payload)
        verify("periodic recovery", tuple(i % 6 == 0 for i in range(6 * cycles + 1)),
               expected)
        undo = backwards(payload)
        verify("reverse overlap", expected[::-1], compare(undo))
        counts = count_checks(payload, expected, original, proposal)
        print("overlapping failures", length, counts)
        assert counts["reverse"] == (5 * cycles + 2, 3 * cycles,
                                     (length + 6) * cycles + 2, length - 1)
        assert counts["deferred"] == counts["two_pass"] == (
            5 * cycles + 2, 3 * cycles, 8 * cycles + 2, 1)
        undone = count_checks(undo, expected[::-1], original, proposal)
        print("same versions, undo order", length, undone)
        assert undone["reverse"] == undone["two_pass"] == counts["deferred"]
        assert undone["deferred"] == counts["reverse"]

    blocker = ("roster", ((1, 2, 3, 1), (4,)), tuple((1, (i,)) for i in range(5, 133)))
    expected = compare(blocker)
    counts = count_checks(blocker, expected, original, proposal)
    print("persistent failure", counts)
    assert counts["reverse"] == (1, 1, 4, 3)
    assert counts["two_pass"] == (130, 1, 133, 3)

    for expected, replies in saved:
        for name, got in replies:
            verify(name + " retained", expected, got)
    print("PASS", len(saved), "jobs", 4 * len(saved), "full replies checked twice")


if __name__ == "__main__":
    main()
