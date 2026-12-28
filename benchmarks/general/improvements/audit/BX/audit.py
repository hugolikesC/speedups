"""Check first-match recovery and a small filter for reversible hidden edits."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations, product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rule_for(kind, rule):
    if kind == "quote":
        need, budget = rule
        return 1, lambda row: row[0][1] <= budget and row[0][0] >= need
    if kind == "room":
        return 2, lambda row: row[1][0] - row[0][1] < rule
    if kind == "quota":
        return 3, lambda row: sum(row) > rule
    raise ValueError(kind)


def reference(payload):
    kind, rule, version, edits = payload
    width, accepts = rule_for(kind, rule)

    def first(row):
        starts = range(len(row) - width + 1)
        return next((j for j in starts if accepts(row[j:j + width])), -1)

    answers = [first(version)]
    for i, value in edits:
        version = version[:i] + (value,) + version[i + 1:]
        answers.append(first(version))
    return tuple(answers)


def filter_hidden(payload, evaluate):
    """Prove index zero survives a block, then drop reversals of that block."""
    kind, rule, initial, writes = payload
    width, accepts = rule_for(kind, rule)
    committed = {}
    pending = set()
    kept = []
    gather = [0]
    anchor = len(initial) >= width and accepts(initial[:width])
    start = peak = 0

    for t, (i, x) in enumerate(writes):
        if anchor and i >= width:
            if x == committed.get(i, initial[i]):
                pending.discard(i)
            else:
                pending.add(i)
            peak = max(peak, len(pending))
            gather.append(len(kept))
            if not pending:
                # Every cell is back to its value at the last retained edit.
                start = t + 1
            continue

        # Keep any unresolved block in its original order before this write.
        # This preserves intermediate validity, including appointment order.
        for j in range(start, t + 1):
            p, value = writes[j]
            kept.append(writes[j])
            committed[p] = value
        start = t + 1
        pending.clear()
        if i < width and len(initial) >= width:
            anchor = accepts(tuple(committed.get(p, initial[p]) for p in range(width)))
        gather.append(len(kept))

    # Any remaining suffix has the same winner and no later observer.
    partial = evaluate((kind, rule, initial, tuple(kept)))
    return tuple(partial[j] for j in gather), len(kept), peak


def family(kind, n):
    """Two possible values per position. All low settings fail their rules."""
    if kind == "quote":
        return (4, 7), ((4, 8),) * n, ((4, 7),) * n
    if kind == "room":
        low = tuple((10 * i + 2, 10 * i + 9) for i in range(n))
        high = tuple((10 * i, 10 * i + 12) for i in range(n))
        return 2, low, high
    return 6, (2,) * n, (3,) * n


def histories(kind):
    rule, low, high = family(kind, 3)
    choices = tuple((i, x) for i in range(3) for x in (low[i], high[i]))
    for initial in product(*zip(low, high)):
        for writes in product(choices, repeat=3):
            yield kind, rule, initial, writes

    rule, low, high = family(kind, 13)
    for order in permutations((0, 1, 6, 11, 12)):
        activations = tuple((i, high[i]) for i in order)
        for undo in (order, order[::-1], order[1:] + order[:1]):
            yield kind, rule, low, activations + tuple((i, low[i]) for i in undo)


def limits(kind):
    for n in (0, 1, 2, 3, 63, 64, 65, 257):
        rule, low, high = family(kind, n)
        if n:
            positions = (n - 1, 0, n // 2, 0)
            writes = tuple((i, high[i]) for i in positions)
            writes += tuple((i, low[i]) for i in positions[::-1])
        else:
            writes = ()
        yield kind, rule, low, writes

    big = 10**80
    if kind == "quote":
        yield kind, (big, big), ((big - 1, 0), (big, big)), (
            (0, (big, big + 1)), (1, (0, 0)), (0, (big, big)))
    elif kind == "room":
        yield kind, 2, ((0, big - 2), (big, big + 4), (big + 6, big + 9)), (
            (1, (big - 1, big + 5)), (1, (big, big + 5)), (1, (big, big + 4)))
    else:
        yield kind, 3 * big, (big,) * 8, ((5, big + 1), (2, big + 1), (5, big), (2, big))


def rollback(kind, groups):
    """Each group touches a disjoint block of candidate starts, in reverse."""
    width = {"quote": 1, "room": 2, "quota": 3}[kind]
    rule, low, high = family(kind, width * (groups + 1))
    writes = [(0, high[0])]
    for right in range(groups, 0, -4):
        positions = tuple(width * j for j in range(right, right - 4, -1))
        writes.extend((i, high[i]) for i in positions)
        writes.extend((i, low[i]) for i in positions)
    writes.append((0, low[0]))
    return kind, rule, low, tuple(writes)


def verify(label, payload, got, expected):
    if type(got) is not tuple or len(got) != len(expected):
        raise AssertionError((label, payload, "type or length", expected, got))
    for step, (actual, desired) in enumerate(zip(got, expected)):
        if type(actual) is not int or actual != desired:
            prefix = payload[:3] + (payload[3][:step],)
            raise AssertionError((label, "first failing prefix", prefix, desired, actual))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: audit.py trial.py improved.py")
    direct = load("original", sys.argv[1]).direct
    improved = load("candidate", sys.argv[2]).improved
    retained = []
    total = 0

    def check(payload):
        nonlocal total
        expected = reference(payload)
        filtered, kept, peak = filter_hidden(payload, improved)
        for label, result in (("direct", direct(payload)), ("improved", improved(payload)),
                              ("filtered", filtered)):
            verify(label, payload, result, expected)
            retained.append((label, payload, result, expected))
        total += len(expected)
        return expected, kept, peak

    for kind in ("quote", "room", "quota"):
        for payload in histories(kind):
            check(payload)
        for payload in limits(kind):
            check(payload)
        payload = rollback(kind, 128)
        answers, kept, peak = check(payload)
        width, _ = rule_for(*payload[:2])
        writes = len(payload[-1])
        assert answers == (-1,) + (0,) * (writes - 1) + (-1,)
        assert kept == 2 and peak == 4
        # Count from disjoint affected windows, without inspecting the engine.
        starts = set()
        for i, _ in payload[-1][1:-1]:
            starts.update(range(i - width + 1, i + 1))
        assert starts == set(range(1, len(payload[2]) - width + 1))
        print(kind, f"cells={len(payload[2])} writes={writes}",
              f"distinct_hidden_starts={len(starts)} retained_writes={kept}",
              f"peak_pending_cells={peak}")

    for item in retained:
        verify(*item)
    print(f"PASS jobs={len(retained) // 3} answer_positions={total} saved_replies={len(retained)}")


if __name__ == "__main__":
    main()
