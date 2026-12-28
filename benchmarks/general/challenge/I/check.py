"""Run with the path to the reference trial.py as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate, product
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def width(line):
    total = column = 0
    for char in line:
        cells = 8 - column % 8 if char == "\t" else 1
        total += cells
        column = 0 if char in "\r\n" else column + cells
    return total


def oracle(op, item):
    if op == "board":
        return all(width(line) <= 56 for line in item)
    if op == "stock":
        return min(accumulate(item[1], initial=item[0])) >= 0
    if op == "ink":
        return sum(1 for byte in item if byte == 35) * 4 <= len(item) * 3
    assert op == "label"
    return bool(item)


def expected(payload):
    op, initial, edits = payload
    flags = [oracle(op, item) for item in initial]
    result = [all(flags)]
    for i, item in edits:
        flags[i] = oracle(op, item)
        result.append(all(flags))
    return tuple(result)


def exact(result, answer):
    assert type(result) is tuple and all(type(x) is bool for x in result)
    assert result == answer


def verify(ref, mine, payload):
    answer = expected(payload)
    replies = [run(payload) for run in
               (mine.competitor, ref.direct, ref.strong, ref.optimized, mine.competitor)]
    for result in replies:
        exact(result, answer)
    return replies[0], answer


def calls(engine, payload, answer):
    op, initial, edits = payload
    total = lines = bounds = ambiguous = 0

    def checked(item):
        nonlocal total, lines, bounds, ambiguous
        total += 1
        if op == "board":
            # Both predicates walk lines in order until a violation.
            for line in item:
                lines += 1
                if len(line) <= 56:
                    bounds += 1
                    ambiguous += len(line) + 7 * line.count("\t") > 56
                if width(line) > 56:
                    break
        return oracle(op, item)

    exact(engine(checked, initial, edits), answer)
    return total, lines, bounds, ambiguous


def report(ref, mine, payload, name):
    result, answer = verify(ref, mine, payload)
    op, initial, edits = payload
    eager = len(initial) + len(edits)
    submitted, expanded, _, _ = calls(ref.validate_updates, payload, answer)
    if op == "label":
        challenger = eager
    else:
        challenger, _, bounds, ambiguous = calls(mine._deferred, payload, answer)
    print(f"{name:18} items={len(initial):2} edits={len(edits):3} "
          f"eager={eager:3} submitted={submitted:3} challenger={challenger:3}")
    if op == "board":
        print(f"  tab expansions {expanded} vs {ambiguous}, plus {bounds} tab counts")
    return result, answer


def adversaries():
    good, bad = (3, (-3, 1)), (3, (-4,))
    initial = (good,) * 34
    for first in (True, False):
        updates = [(i, (i, (-1,))) for i in range(2, 34)]
        updates.insert(0 if first else len(updates), (1, bad))
        edits = [(0, bad)] + updates + [(0, good)]
        edits += [(i, (i, (-2,))) for i in range(2, 34)] + [(1, good)]
        yield ("older failure" if first else "newer failure"), ("stock", initial, tuple(edits))
    # Distinct writes in the first episode and heavy overwriting in the next.
    edits = [(0, bad), (1, good), (2, good), (0, good), (0, bad)]
    edits.extend((1 + i % 3, (i, (1, -1))) for i in range(120))
    edits.append((0, good))
    yield "change of pattern", ("stock", (good,) * 8, tuple(edits))


def random_cases(ref, mine):
    saved = []
    for seed in (1, 2):
        rng = Random(seed)
        for op in ("board", "stock", "ink", "label"):
            def value():
                if op == "board":
                    return tuple("".join(rng.choices("AZ 01\t\r\n\0", k=rng.randrange(75)))
                                 for _ in range(rng.randrange(7)))
                if op == "stock":
                    return rng.randrange(-5, 40), tuple(rng.randrange(-24, 25)
                                                        for _ in range(rng.randrange(25)))
                if op == "ink":
                    return bytes(rng.choices((0, 35, 35, 35, 35, 35, 255), k=rng.randrange(150)))
                return rng.choice(("", "ok", "\0", "  ", "edited"))

            for n in (0, 1, 2, 7, 31):
                initial = tuple(value() for _ in range(n))
                edits = tuple((rng.randrange(n), value()) for _ in range(100 if n else 0))
                saved.append(verify(ref, mine, (op, initial, edits)))
    for op, items in (
        ("board", ((), ("x" * 56,), ("\t" * 7,), ("x" * 55 + "\t",),
                   ("x" * 54 + "\r\t",), ("a\n\t" * 6,), ("x" * 57,))),
        ("stock", ((-1, (100,)), (0, ()), (2**120, (-(2**120), -1, 50)))),
        ("ink", (b"", b"###.", b"####.", b"#" * 4 + b"\0" * 2, bytes(range(256)))),
        ("label", ("", "0", " ", "")),
    ):
        saved.append(verify(ref, mine, (op, items, tuple(enumerate(reversed(items))))))
    for actual, answer in saved:
        exact(actual, answer)
    print("PASS", len(saved), "binary and boundary jobs with retained replies")


def exhaustive(ref, mine):
    # Realize all Boolean patterns. Each predicate call must see the current
    # version and a version can be tested at most once.
    count = 0
    for n in range(4):
        actions = tuple(product(range(n), (False, True)))
        for flags in product((False, True), repeat=n):
            initial = tuple((i, 0, ok) for i, ok in enumerate(flags))
            for length in range(5):
                for edits in product(actions, repeat=length):
                    live = list(initial)
                    seen = set()
                    answer = [all(flags)]

                    def test(token):
                        assert live[token[0]] is token and token not in seen
                        seen.add(token)
                        return token[2]

                    def updates():
                        for version, (i, ok) in enumerate(edits, 1):
                            live[i] = i, version, ok
                            answer.append(all(t[2] for t in live))
                            yield i, live[i]

                    result = mine._deferred(test, initial, updates())
                    exact(result, tuple(answer))
                    assert len(result) == len(edits) + 1
                    labels = "label", flags, edits
                    exact(mine.competitor(labels), result)
                    exact(ref.optimized(labels), result)
                    count += 1
    print("PASS", count, "short streams, exact types and current-version checks")


def main():
    if len(sys.argv) != 2 or not __debug__:
        raise SystemExit("Usage with assertions enabled: python3 -B check.py path/to/trial.py")
    ref = load("reference", Path(sys.argv[1]).resolve())
    mine = load("candidate", Path(__file__).resolve().with_name("competitor.py"))
    held = []
    for seed in (1, 2):
        cases = ref.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for job in cases.values():
            held.append(report(ref, mine, job, f"seed {seed} {job[0]}"))
    for name, job in adversaries():
        held.append(report(ref, mine, job, name))
    random_cases(ref, mine)
    exhaustive(ref, mine)
    for actual, answer in held:
        exact(actual, answer)
    print("PASS  complete replies match all three reference implementations")


if __name__ == "__main__":
    main()
