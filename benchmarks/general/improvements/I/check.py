"""Compare complete histories, including retained answers and test counts."""

import importlib.util
from itertools import accumulate, product
import sys

from improved import approvals, improved


def load(name, path):
    # Only use the reviewed implementations. Loading a module runs its code.
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def width(text):
    column = total = 0
    for char in text:
        step = 8 - column % 8 if char == "\t" else 1
        total += step
        column = 0 if char in "\r\n" else column + step
    return total


def truth(op, value):
    if op == "board":
        return all(width(row) <= 56 for row in value)
    if op == "stock":
        opening, deltas = value
        return min(accumulate(deltas, initial=opening)) >= 0
    if op == "ink":
        return 4 * sum(c != 35 for c in value) >= len(value)
    assert op == "label"
    return bool(value)


def oracle(payload):
    op, initial, edits = payload
    versions = tuple(truth(op, x) for x in initial) + tuple(
        truth(op, x) for key, x in edits)
    state = list(versions[:len(initial)])
    expected = [all(state)]
    visits = len(state) if expected[0] else state.index(False) + 1
    for i, (key, value) in enumerate(edits, len(initial)):
        state[key] = versions[i]
        ok = all(state)
        visits += len(state) if ok else state.index(False) + 1
        expected.append(ok)
    return tuple(expected), versions, visits


def verify(name, got, expected):
    if (type(got) is not tuple or any(type(b) is not bool for b in got)
            or got != expected):
        raise AssertionError((name, got, expected))


def certificate(payload, versions, answers):
    """Minimum number of opaque version truths needed in hindsight."""
    _, initial, edits = payload
    n = len(initial)
    live = list(range(n))
    end = [len(answers)] * len(versions)
    for instant, (key, _) in enumerate(edits, 1):
        end[live[key]] = instant
        live[key] = n + instant - 1
    live = list(range(n))
    required = set()
    covered_until = 0
    for instant, ok in enumerate(answers):
        if instant:
            live[edits[instant - 1][0]] = n + instant - 1
        if ok:
            required.update(live)
        elif instant >= covered_until:
            witness = max((i for i in live if not versions[i]), key=end.__getitem__)
            required.add(witness)
            covered_until = end[witness]
    return len(required)


def brute_certificate(payload, versions, answers):
    """Small check of the lower bound by enumerating all test subsets."""
    _, initial, edits = payload
    n = len(initial)
    active = list(range(n))
    demands = []
    for t, ok in enumerate(answers):
        if t:
            active[edits[t - 1][0]] = n + t - 1
        mask = sum(1 << i for i in active if versions[i] == ok)
        demands.append((ok, mask))
    return min(chosen.bit_count() for chosen in range(1 << len(versions))
               if all((chosen & mask == mask) if ok else (chosen & mask)
                      for ok, mask in demands))


def count_versions(policy, payload, versions, expected):
    # The three generic policies see opaque version numbers. The predicate
    # returns the same recorded answers as for the original immutable items.
    op, initial, edits = payload
    n = len(initial)
    owners = tuple(range(n)) + tuple(key for key, _ in edits)
    live = list(range(n))
    seen = set()

    def stream():
        for token, (key, value) in enumerate(edits, n):
            live[key] = token
            yield key, token

    def test(token):
        assert live[owners[token]] == token and token not in seen
        seen.add(token)
        return versions[token]

    result = policy(test, tuple(range(n)), stream())
    verify(policy.__name__, result, expected)
    return len(seen)


def compare(original, rival, payload, name=None, saved=None):
    expected, versions, visits = oracle(payload)
    for method in (original.direct, original.strong, original.optimized,
                   rival.competitor, improved):
        answer = method(payload)
        verify(method.__name__, answer, expected)
        if saved is not None:
            saved.append((method.__name__, answer, expected))
    if name is None:
        return
    deferred = count_versions(original.validate_updates, payload, versions, expected)
    # The two label specializations read each initial and replacement truth
    # once. They do not call the corresponding generic policies.
    if payload[0] == "label":
        challenger = proposed = len(versions)
    else:
        challenger = count_versions(rival._deferred, payload, versions, expected)
        proposed = count_versions(approvals, payload, versions, expected)
    lower = certificate(payload, versions, expected)
    assert lower <= min(visits, len(versions), deferred, challenger, proposed)
    print(name, len(expected), sum(expected), visits, len(versions),
          deferred, challenger, proposed, lower)


def boundaries():
    for op in ("board", "stock", "ink", "label"):
        yield op, (), ()
    pages = ((), ("\t" * 7,), ("\t" * 8,), ("a" * 56,), ("b" * 57,),
             ("x" * 48 + "\t",), ("x" * 49 + "\t", "é" * 56),
             ("x" * 48 + "\n\t",), ("x" * 47 + "\r\t",),
             ("a\tb\t" * 3 + "c\t",), ("\t" * 6 + "x" * 9,))
    plans = ((-1, (3,)), (0, ()), (2, (-2, 2)), (2, (-3, 5)),
             (2**80, (-2**80, 1)), (1, (0, -1, -1, 99)))
    tiles = (b"", b"#", b"#.##", b"####.", b"\x00#\xff", b".", b"#" * 7 + b"..")
    labels = ("", " ", "\x00", "ready", "", "é")
    for op, values in (("board", pages), ("stock", plans),
                       ("ink", tiles), ("label", labels)):
        yield op, values, ()
        yield op, (values[0],), tuple((0, x) for x in values + values[::-1])
        edits = tuple((i % 3, x) for i, x in enumerate(values * 3))
        yield op, values[:3], edits
    # Replacements can mask an unread initial failure or overtake a
    # candidate that was held across a failed repair.
    yield ("stock", ((-1, ()), (-1, ()), (1, ()), (-1, ())),
           ((1, (1, ())), (0, (-2, ())), (1, (-2, ())), (0, (-3, ())),
            (0, (4, ())), (3, (1, ())), (1, (0, ())), (3, (0, ()))))
    yield ("ink", (b"####", b"####", b"#."),
           ((0, b"#"), (1, b"...."), (0, b"##"), (2, b"#"), (0, b".."),
            (1, b"#"), (2, b"."), (1, b"")))


def exhaustive(original, rival):
    total = proven = 0
    for op, values in (("ink", (b".#", b"####")), ("label", ("yes", ""))):
        for size, limit in ((2, 4), (3, 3)):
            writes = tuple(product(range(size), values))
            for initial in product(values, repeat=size):
                for length in range(limit + 1):
                    for edits in product(writes, repeat=length):
                        payload = op, initial, edits
                        compare(original, rival, payload)
                        if op == "ink" and size == 2 and length == 3:
                            expected, versions, _ = oracle(payload)
                            assert certificate(payload, versions, expected) == (
                                brute_certificate(payload, versions, expected))
                            proven += 1
                        total += 1
    return total, proven


def retries(original, rival):
    # Enumerate values along a fixed sequence with enough retries for
    # multiple transfers. Include an unread initial suffix in half the jobs.
    positions = (0, 1, 0, 2, 0, 1, 0, 0, 2, 1, 3)
    total = 0
    for values in product((b"#", b"."), repeat=1 + len(positions)):
        initial = (values[0], b".", b".", b".")
        payload = "ink", initial, tuple(zip(positions, values[1:]))
        compare(original, rival, payload)
        expected, versions, _ = oracle(payload)
        count_versions(approvals, payload, versions, expected)
        total += 1
    return total


def stress():
    # Generate distinct values of each truth without changing their cost
    # substantially. A failing version falls one short and recovers later.
    def plan(serial, good):
        return serial, (-serial - int(not good), 1)

    def stock(initial, changes):
        items = tuple(plan(i, flag) for i, flag in enumerate(initial))
        edits = tuple((key, plan(i, flag))
                      for i, (key, flag) in enumerate(changes, len(items)))
        return "stock", items, edits

    retry = [(0, False)] * 96
    overlap = [(0, False), (1, False)] + retry + [(0, True), (1, True)]
    yield "lasting", stock([True, True], overlap)
    # The same overlap in two other item representations, with distinct
    # versions. All values here are ordinary immutable domain objects.
    rows = tuple((k, ((str(t) if good else "x" * 57 + str(t)),))
                 for t, (k, good) in enumerate(overlap))
    yield "lasting-board", ("board", (("top",), ("bottom",)), rows)
    tiles = tuple((k, (b"." if good else b"#") * (8 + t))
                  for t, (k, good) in enumerate(overlap))
    yield "lasting-ink", ("ink", (b".#", b"#."), tiles)
    yield "unread", stock([False, False] + [True] * 96, retry)
    # The first key stops changing immediately after a transfer to the
    # second. The displaced replacement should have priority over noise.
    crossing = [(0, False), (1, False), (0, False), (0, False), (2, True)]
    yield "reverse", stock([True] * 3, crossing + [(1, False)] * 96)
    # The held version always passes and is superseded while blocked.
    churn = [(1, True), (0, False), (0, False)] * 48
    yield "probe-loss", stock([True, True], [(0, False)] + churn
                              + [(1, True), (0, True)])
    # The last dirty key hides a failure. A newest-first walk finds it sooner.
    updates = [(i, i != 8) for i in range(1, 9)]
    yield "order-loss", stock([True] * 9, [(0, False)] + updates + [(0, True)]
                              + [(i, True) for i in range(1, 9)])
    # After two successful repairs, the oldest remaining failure stays
    # untouched. The newest changes repeatedly after a passing probe.
    fog = [(0, False), (1, False), (2, False), (0, True), (3, False),
           (1, True), (4, True)] + [(3, False)] * 96
    yield "hidden-loss", stock([True] * 5, fog)
    # A newer distractor is refreshed before every repair. An algorithm
    # reserving only the latest slot would miss the earlier failure.
    yield "stale-loss", stock([True] * 5, fog[:6] + [(4, True), (3, False)] * 96)
    # New passing edits must not continually jump ahead of a surviving
    # failure that predates the first unsuccessful repair.
    yield "queue-loss", stock([True] * 6, fog[:6] + [(4, True), (3, False),
                              (5, True)] + [(3, False)] * 96)
    # Trigger the original eager fallback before a different editing pattern.
    start = [(0, False), (1, True), (0, True), (2, False)]
    yield "switch", stock([True] * 6, start + [(i % 2, True) for i in range(96)]
                          + [(2, True)])
    # Several missing labels at once, including writes to an already empty one.
    yield "label-spill", ("label", ("", "", "", "x"),
                          ((0, ""), (3, ""), (1, "y"), (2, "z"), (3, ""),
                           (0, "s"), (3, "t"), (0, ""), (0, "a")))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Expected trial.py and competitor.py")
    original = load("original", sys.argv[1])
    rival = load("challenger", sys.argv[2])
    saved = []
    print("case replies approvals direct eager submitted rival improved certificate")
    for seed in (1, 2):
        for payload in original.cases(seed).values():
            compare(original, rival, payload, f"{payload[0]}-{seed}", saved)
    for name, payload in stress():
        compare(original, rival, payload, name, saved)
    edges = tuple(boundaries())
    for payload in edges:
        compare(original, rival, payload, saved=saved)
    total, proven = exhaustive(original, rival)
    print("boundary jobs", len(edges), "exhaustive jobs", total,
          "brute certificate comparisons", proven,
          "retry jobs", retries(original, rival))
    for name, answer, expected in saved:
        verify(name, answer, expected)
    print("saved replies", len(saved), "passed")


if __name__ == "__main__":
    main()
