"""Compare online group replies, including the numeric types of FIFO balances."""

import importlib.util
import sys
from bisect import bisect_left
from fractions import Fraction
from itertools import product


KINDS = ("notify", "fill", "dispatch")
ARGS = {"notify": (0, 1, 3), "fill": (1, 3, 7),
        "dispatch": ((0, 0), (1, 0), (2, 0))}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(left, right):
    if type(left) is not type(right):
        return False
    if type(left) is tuple:
        return len(left) == len(right) and all(same(x, y) for x, y in zip(left, right))
    return left == right


def reference(payload):
    kind, initial, rows, requests = payload
    labels = list(initial)
    replies = []
    for edits, target, arg in requests:
        for index, label in edits:
            labels[index] = label
        members = [i for i, key in enumerate(labels) if key == target]
        if kind == "notify":
            answer = tuple(rows[i][0] for i in members if rows[i][1] & arg)
        elif kind == "dispatch":
            x, y = arg
            ranked = [(abs(rows[i][1] - x) + abs(rows[i][2] - y), i) for i in members]
            if ranked:
                distance, i = min(ranked)
                answer = distance, rows[i][0]
            else:
                answer = None
        else:
            remaining = arg
            picks = []
            for i in members:
                lot, stock = rows[i]
                units = stock if stock < remaining else remaining
                picks.append((lot, units))
                remaining = remaining - units
                if remaining == 0:
                    break
            answer = tuple(picks), remaining
        replies.append(answer)
    return tuple(replies)


def prefix_quote(payload):
    """Single-bin alternative. Discard the discovered suffix on a relevant edit."""
    kind, initial, rows, requests = payload
    assert kind == "fill"
    target = requests[0][1]
    labels = list(initial)
    prefix = []
    end = examined = retired = 0
    replies = []

    def members():
        nonlocal end, examined
        yield from prefix
        while end < len(labels):
            i = end
            end += 1
            examined += 1
            if labels[i] == target:
                prefix.append(i)
                yield i

    for edits, key, order in requests:
        assert key == target
        for i, new in edits:
            old = labels[i]
            labels[i] = new
            if i < end and (old == target) != (new == target):
                keep = bisect_left(prefix, i)
                retired += len(prefix) - keep
                del prefix[keep:]
                end = i
        picks = []
        for i in members():
            lot, amount = rows[i]
            taken = min(order, amount)
            picks.append((lot, taken))
            order -= taken
            if not order:
                break
        replies.append((tuple(picks), order))
    return tuple(replies), examined, retired


def small_histories():
    # Every binary labeling of two rows and every ordered word of up to
    # two assignments. The return to the original state tests saved replies.
    choices = tuple(product(range(2), repeat=2))
    for kind, rows in (("notify", ((19, 1), (4, 2))),
                       ("fill", ((19, 1), (4, 3))),
                       ("dispatch", ((19, 0, 0), (4, 2, 0)))):
        for initial in product(range(2), repeat=2):
            undo = tuple(enumerate(initial))
            for length in range(3):
                for edits in product(choices, repeat=length):
                    for target, a, b in product(range(2), ARGS[kind], ARGS[kind]):
                        requests = (((), target, a), (edits, target, a),
                                    ((), 1 - target, b), ((), target, b),
                                    (undo, target, b), ((), target, a))
                        yield kind, initial, rows, requests


def stages(kind, base):
    # Partial discovery, an intentionally poor byte filter, completion
    # and finally edits involving both absent and pre-existing labels.
    n = 64
    labels = (base,) * (n - 1) + (base + 1,)
    if kind == "dispatch":
        rows = tuple((n - i, 2 * i, 0) for i in range(n))
        early, late = (0, 0), (1, 0)
    else:
        rows = tuple((n - i, 1 + i % 2) for i in range(n))
        early, late = 1, 3 if kind == "notify" else 2 * n
    requests = [((), base, early)]
    requests.extend(((), base + 256 * j, late) for j in range(1, 11))
    fresh = base - 1
    requests.extend((
        (((1, fresh), (n - 1, base)), base, early),
        ((), base, late),
        (((0, fresh),), base, early),
        ((), fresh, late),
        (tuple((i, fresh) for i in range(n)), base, late),
        (((1, base), (0, base), (0, fresh), (0, base)), base, late),
        ((), base, late),
    ))
    return kind, labels, rows, tuple(requests)


def churn():
    n = 512
    rows = tuple((i, 1) for i in range(n))
    requests = [((), 7, n + 1), ((), 7, 1)]
    for step in range(127):
        requests.append((((1, 9 if step % 2 == 0 else 7),), 7, 1))
    requests.append(((), 7, n + 1))
    return "fill", (7,) * n, rows, tuple(requests)


def numeric_cases():
    # Positive quantities and orders, with no tolerance in the reply type.
    yield "half order", ("fill", (0,), ((1, 1),), (((), 0, 0.5),))
    yield "half lots", ("fill", (0, 0), ((1, 0.5), (2, 0.5)), (((), 0, 1),))
    yield "rational", ("fill", (0,), ((1, 1),), (((), 0, Fraction(1, 2)),))
    yield "rounded subtraction", (
        "fill", (0, 0), ((1, float(2**53)), (2, 1)), (((), 0, 2**53 + 1),))
    yield "retained", (
        "fill", (0, 0), ((1, 1), (2, 1)),
        (((), 0, 1), ((), 0, 1.0), (((1, 1),), 0, 1.0),
         (((0, 1),), 0, 1.0), (((0, 0),), 0, 1)))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Pass trial.py and improved.py as the two arguments.")
    trial = load("reviewed_trial", sys.argv[1])
    target = load("reviewed_improvement", sys.argv[2])
    jobs = replies = failures = bad_replies = 0

    def check(name, payload):
        nonlocal jobs, replies, failures, bad_replies
        expected = reference(payload)
        direct = trial.direct(payload)
        if not same(expected, direct):
            raise AssertionError(("reference disagrees with direct", name, payload, expected, direct))
        actual = target.improved(payload)
        jobs += 1
        replies += len(expected)
        if not same(expected, actual):
            failures += 1
            print("MISMATCH", name, "input", repr(payload))
            print("reference and direct", repr(expected))
            print("improved", repr(actual))
            if isinstance(actual, tuple):
                bad_replies += abs(len(expected) - len(actual))
                bad_replies += sum(not same(a, b) for a, b in zip(expected, actual))
            else:
                bad_replies += len(expected)
        return expected

    for payload in small_histories():
        history = check("binary histories", payload)
        assert same(history[0], history[-1])
    for kind in KINDS:
        check("empty stream", (kind, (), (), ()))
        check("empty table", (kind, (), (), tuple(((), 0, arg) for arg in ARGS[kind])))
        for base in (0, 1 << 110, -(1 << 110)):
            check("stage transitions", stages(kind, base))

    payload = churn()
    expected = check("dense suffix edits", payload)
    alternate, examined, retired = prefix_quote(payload)
    assert same(expected, alternate)
    n = len(payload[1])
    moves = len(payload[3]) - 3
    assert (examined, retired) == (2 * n - 1, n - 1)
    print("Dense list shifts by construction", moves * (n - 2),
          "alternative label visits", examined, "retired positions", retired)
    print("Integer jobs", jobs, "replies", replies, "failing jobs", failures)

    for name, payload in numeric_cases():
        expected = check(name, payload)
        assert same(prefix_quote(payload)[0], expected)
    print("All jobs", jobs, "replies", replies,
          "failing jobs", failures, "differing replies", bad_replies)
    if failures:
        raise SystemExit("MISMATCH in complete replies")
    print("PASS")


if __name__ == "__main__":
    main()
