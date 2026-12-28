"""Small unit-by-unit oracle independent of all three implementations."""

from itertools import product
from random import Random

from experiment import Cadence, Doubling, Once, run


def reference(rows):
    live = {}
    out = []
    for i, (amount, key, op, arg) in enumerate(rows):
        for name in live:
            rule, age, count, carry = live[name]
            for _ in range(amount):
                age += 1
                old = count
                if isinstance(rule, Cadence):
                    carry += rule.rate
                    while carry >= rule.period:
                        count += 1
                        carry -= rule.period
                elif isinstance(rule, Doubling):
                    if age == carry:
                        carry *= 2
                        count += 1
                elif age == rule.limit:
                    count += 1
                for j in range(old + 1, count + 1):
                    out.append((i, name, "event", j))
            live[name] = rule, age, count, carry

        if op == "bind":
            live[key] = arg, 0, 0, arg.first if isinstance(arg, Doubling) else 0
        elif op == "drop":
            live.pop(key, None)
        elif op == "move":
            value = live.pop(key)
            assert arg not in live
            live[arg] = value
        elif op == "read" and key in live:
            out.append((i, key, "read", live[key][1:3]))
    return out, tuple((key, *value[:3]) for key, value in live.items())


def check(rows):
    expected, final = reference(rows)
    for mode in ("direct", "per_key", "jump"):
        out = []
        state, c = run(rows, out.append, mode)
        assert out == expected and state == final, (mode, rows)
        assert c.events + c.reads == len(out) and c.final == len(state)
        assert c.rows == len(rows) and c.ranks <= c.visits
    return c


def mixed(seed):
    rng = Random(seed)
    rules = (Once(2), Once(7), Doubling(3), Cadence(7, 3), Cadence(2, 5))
    live = set()
    for i in range(160):
        k = rng.randrange(6)
        n = rng.randrange(6)
        choice = rng.randrange(5)
        if choice == 0:
            live.add(k)
            yield n, k, "bind", rng.choice(rules)
        elif choice == 1:
            live.discard(k)
            yield n, k, "drop", None
        elif choice == 2 and k in live and (k + 1) % 6 not in live:
            new = (k + 1) % 6
            live.remove(k)
            live.add(new)
            yield n, k, "move", new
        else:
            yield n, k if choice == 3 else (1 << 80) + i, "read", None


def main():
    check([])
    # Equal deadlines, orphaned bounds, live replacement, and missed reads.
    start = [(0, k, "bind", Once(2)) for k in (0, 1)]
    actions = [(0, 0, "drop", None), (1, 1, "drop", None),
               (0, 0, "bind", Cadence(5, 2)), (1, 1, "bind", Doubling(1)),
               (2, 0, "read", None), (0, 1, "read", None)]
    for chain in product(actions, repeat=4):
        check(start + list(chain) + [(7, 2, "read", None)])

    # A displaced second deadline can survive both removals as a stale bound.
    stale = start + [(0, 1, "drop", None), (0, 0, "drop", None),
                     (0, 1, "bind", Once(4)), (2, 1, "read", None),
                     (0, 1, "move", 9), (2, 9, "read", None)]
    assert check(stale).stale == 1

    # Row 3 starts 32 eager rows. Change identities just around rearming.
    dense = [(0, k, "bind", Cadence(1)) for k in (8, 4)]
    dense += [(1, 8, "read", None)] * 31
    dense += [(1, 8, "move", 9), (0, 4, "bind", Once(2)),
              (1, 9, "move", 10), (1, 4, "drop", None),
              (1, 4, "bind", Cadence(2, 5)), (5, 4, "read", None)]
    assert check(dense[:35]).eager_rows == 32

    for rows in (dense, list(mixed(1)), list(mixed(2))):
        for end in range(1, len(rows) + 1):
            check(rows[:end])

    # Huge silent jumps still change age. Verify without a unit-sized loop.
    n = 10**24
    events = []
    state, c = run([(0, 0, "bind", Once(n)), (n - 1, 0, "read", None),
                    (1, 0, "move", 7), (0, 0, "bind", Once(1))], events.append)
    assert events == [(1, 0, "read", (n - 1, 0)), (2, 0, "event", 1)]
    assert state == ((7, Once(n), n, 1), (0, Once(1), 0, 0))
    assert c.singles == c.ranks == 1
    print("passed 1296 short traces, boundary cases, all mixed prefixes and a large jump")


if __name__ == "__main__":
    main()
