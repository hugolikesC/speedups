"""Check the generated batches and time all six fixed short-circuit orders."""

import random
import re
import struct
import sys
from copy import deepcopy
from itertools import permutations
from statistics import median
from time import perf_counter_ns

if __package__:
    from .cases import cases
else:
    from cases import cases


ORDERS = tuple(permutations(range(3)))
SIZES = {"c-service-feed": 10800, "c-export-stalls": 10800, "c-shift-handoff": 36}


def direct(predicates, rows, order):
    i, j, k = order
    a, b, c = predicates[i], predicates[j], predicates[k]
    return [row for row in rows if a(row) and b(row) and c(row)]


def same_objects(actual, expected):
    assert len(actual) == len(expected)
    assert all(x is y for x, y in zip(actual, expected))


def answers(predicates, row):
    result = tuple(p(row) for p in predicates)
    assert all(type(value) is bool for value in result)
    return result


def boundaries(batches):
    """Exercise inclusive and strict limits independently of random draws."""
    feed, exports, alarms = (predicates for _, predicates, _ in batches)
    event = {"channel": "orders.cart.update", "age_s": 600,
             "payload": '{"stages_ms":[300,300,150]}'}
    assert answers(feed, event) == (True, True, True)
    event = {"channel": "ordersx.cart.update", "age_s": 601,
             "payload": '{"stages_ms":[300,300,149]}'}
    assert answers(feed, event) == (False, False, False)

    warning = "WARN output=csv part=1 retry=timeout"
    alert = {"status": "open", "depth_limit": 50, "depths": [50] * 5 + [51],
             "excerpt": f"INFO output=csv queued\n{warning}\nINFO output=csv part=2 staged"}
    assert answers(exports, alert) == (True, True, True)
    closed = dict(alert, status="closed", depths=[50] * 6, excerpt=warning + "x")
    assert answers(exports, closed) == (False, False, False)

    alarm = {"alarm": 21, "ack_through": 20, "minimum_g": 250, "reference_g": 249,
             "samples": struct.pack(">12H", *([250] * 9 + [249] * 3))}
    assert answers(alarms, alarm) == (True, True, True)
    split = struct.pack(">12H", *([250] * 8 + [249, 249, 250, 249]))
    resolved = dict(alarm, ack_through=21, reference_g=250, samples=split)
    assert answers(alarms, resolved) == (False, False, False)


def check_calls(predicates, rows, truth, accepted):
    """Track a full pass with repeat references and one failure per predicate."""
    twin = deepcopy(accepted)
    assert twin is not accepted and twin == accepted
    probe = [accepted]
    flags = [(True, True, True)]
    for i in range(3):
        only_failure = tuple(j != i for j in range(3))
        assert only_failure in truth
        probe.append(rows[truth.index(only_failure)])
        flags.append(only_failure)
    probe.extend([twin, accepted])
    flags.extend([flags[0], flags[0]])

    calls = []

    def track(i):
        def predicate(row):
            calls.append((i, row))
            return predicates[i](row)
        return predicate

    tracked = tuple(track(i) for i in range(3))
    for order in ORDERS:
        calls.clear()
        same_objects(direct(tracked, probe, order), [accepted, twin, accepted])
        wanted = []
        for row, outcomes in zip(probe, flags):
            for i in order:
                wanted.append((i, row))
                if not outcomes[i]:
                    break
        assert len(calls) == len(wanted)
        assert all(i == j and x is y for (i, x), (j, y) in zip(calls, wanted))


def check_batch(batch, repeat, rng):
    assert type(batch) is tuple and len(batch) == 3
    name, predicates, rows = batch
    assert re.fullmatch(r"c-[a-z0-9]+(?:-[a-z0-9]+)*", name)
    assert type(predicates) is tuple and len(predicates) == 3
    assert type(rows) is list and len(rows) == SIZES[name]
    assert all(type(row) is dict for row in rows)
    original = rows.copy()
    snapshot = deepcopy(rows)
    other_name, other_predicates, copies = repeat
    assert name == other_name and rows == copies
    assert all(x is not y for x, y in zip(rows, copies))

    # Only the independently generated batch supplies the reference answers.
    truth = [answers(other_predicates, row) for row in copies]
    expected = [x for x, flags in zip(rows, truth) if all(flags)]
    assert 0 < len(expected) < len(rows)
    if name == "c-service-feed":
        half = len(rows) // 2
        live, replay = truth[:half], truth[half:]
        assert sum(v[0] for v in live) < sum(v[0] for v in replay)
        assert sum(v[1] for v in live) > sum(v[1] for v in replay)

    times = {order: [] for order in ORDERS}
    order_list = list(ORDERS)
    for _ in range(5):
        rng.shuffle(order_list)
        for order in order_list:
            start = perf_counter_ns()
            actual = direct(predicates, rows, order)
            elapsed = perf_counter_ns() - start
            same_objects(actual, expected)
            del actual
            times[order].append(elapsed / 1e6)

    # Check every Boolean again in reverse traversal, including skipped calls.
    backwards = predicates[::-1]
    for row, flags in zip(reversed(rows), reversed(truth)):
        assert answers(backwards, row) == flags[::-1]
    check_calls(predicates, rows, truth, expected[0])
    same_objects(rows, original)
    assert rows == copies == snapshot

    medians = [median(times[order]) for order in ORDERS]
    print(f"{name}  {len(expected)}/{len(rows)} matches  "
          + "  ".join(f"{ms:.4f}" for ms in medians))
    return medians


def main(seed=451):
    if not __debug__:
        raise RuntimeError("Run check.py with assertions enabled")
    state = random.getstate()
    start = perf_counter_ns()
    batches = cases(seed)
    creation = (perf_counter_ns() - start) / 1e6
    repeat = cases(seed)
    assert type(batches) is list and len(batches) == len(repeat) == 3
    assert [name for name, _, _ in batches] == list(SIZES)
    print(f"seed {seed}  generation {creation:.2f} ms")
    print("Five-run medians in ms, fixed orders 123 132 213 231 312 321")
    rng = random.Random(83)
    results = [check_batch(a, b, rng) for a, b in zip(batches, repeat)]
    boundaries(batches)
    assert random.getstate() == state
    print(f"Sum of medians in ms  given {sum(r[0] for r in results):.3f}  "
          f"fastest per batch {sum(map(min, results)):.3f}  "
          f"slowest per batch {sum(map(max, results)):.3f}")
    print("All checks passed")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 451)
