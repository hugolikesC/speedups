"""Compare the queue, the literal matrices and a separate source timeline."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _take, direct, generate


def generic(state, schedule, ticks):
    assert 0 <= ticks <= 80
    for t in range(ticks):
        result = []
        for row in schedule[t % len(schedule)]:
            value = row[-1]
            for j, x in enumerate(state):
                value += row[j] * x
            result.append(value)
        state = tuple(result)
    return state


def decode(schedule):
    """Recover both original strips from the requests to render new frames."""
    length = len(schedule)
    tags = tuple(s[3][0] for s in schedule)
    assert set(tags) == {0, 1}
    starts = [i for i in range(length) if tags[i] and not tags[i - 1]]
    assert len(starts) == 1
    start = starts[0]
    ordered = schedule[start:] + schedule[:start]
    na = sum(tags)
    nb = length - na
    assert 3 <= na <= 5 and 3 <= nb <= 5
    assert tuple(s[3][0] for s in ordered) == (1,) * na + (0,) * nb
    for i, step in enumerate(ordered):
        seek = i == na - 1 or i == length - 1
        loads = tuple(row[-1] for row in step[:3])
        if seek:
            assert all(v > 0 for v in loads)
        else:
            assert loads[:2] == (0, 0) and loads[2] > 0
        assert step[4][0] + step[3][0] == 1
        assert step[5][1:3] == (int(seek), int(seek))

    a = tuple(row[-1] for row in ordered[-1][:3]) + tuple(s[2][-1] for s in ordered[:na - 1])
    b = tuple(row[-1] for row in ordered[na - 1][:3]) + tuple(s[2][-1] for s in ordered[na:-1])
    for strip in (a, b):
        assert all(2050 <= value <= 10750 for value in strip)
        assert all(abs(x - y) <= 250 for x, y in zip(strip, strip[1:]))
    return a, b, (-start) % length


def account(a, b, phase, ticks):
    """Independent accounting by source positions, with no queue replay."""
    na, nb = len(a) - 2, len(b) - 2
    loops, offset = divmod(phase + ticks, na + nb)
    loops += 1  # The monitor opens during the second pass.
    displayed_a = loops * sum(a[:-2]) + sum(a[:min(na, offset)])
    displayed_b = loops * sum(b[:-2]) + sum(b[:max(0, offset - na)])
    discarded = (loops + int(offset >= na)) * sum(a[-2:]) + loops * sum(b[-2:])
    queue = a[offset:offset + 3] if offset < na else b[offset - na:offset - na + 3]
    return queue + (displayed_a, displayed_b, discarded)


def hand_example():
    a = (3000, 3125, 3300, 3160, 3220)
    b = (4800, 4730, 4920, 5070, 4900, 5110)
    full = tuple(_take(a, b, 1)) + tuple(_take(b, a, 0))
    schedule = full[2:] + full[:2]
    assert decode(schedule) == (a, b, 2)
    # A's last display credits 3300 and discards 3160 + 3220. The next
    # four displays come from B, whose discarded pair costs 4900 + 5110.
    states = (
        (3300, 3160, 3220, 15550, 19520, 16390),
        (4800, 4730, 4920, 18850, 19520, 22770),
        (4730, 4920, 5070, 18850, 24320, 22770),
        (4920, 5070, 4900, 18850, 29050, 22770),
        (5070, 4900, 5110, 18850, 33970, 22770),
        (3000, 3125, 3300, 18850, 39040, 32780),
        (3125, 3300, 3160, 21850, 39040, 32780),
        (3300, 3160, 3220, 24975, 39040, 32780),
        (4800, 4730, 4920, 28275, 39040, 39160),
    )
    for t, expected in enumerate(states):
        assert account(a, b, 2, t) == expected
        assert generic(states[0], schedule, t) == direct(states[0], schedule, t) == expected


def validate(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and len(args) == 3
    state, schedule, count = args
    assert type(count) is int and count == ticks
    assert args == generate(seed, ticks)
    assert type(state) is tuple and len(state) == 6
    assert all(type(v) is int and 0 < v <= 1_000_000 for v in state)
    assert type(schedule) is tuple and 6 <= len(schedule) <= 10
    for step in schedule:
        assert type(step) is tuple and len(step) == 6
        for row in step:
            assert type(row) is tuple and len(row) == 7
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
        # Every already-rendered microsecond has exactly one destination.
        # This property survives composition, including arbitrary powers.
        assert all(sum(row[j] for row in step) == 1 for j in range(6))
        assert sum(row[-1] for row in step) <= 3 * 10750

    source = decode(schedule)
    assert state == account(*source, 0)
    actual = direct(*args)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == generic(*args) == account(*source, ticks), (seed, ticks)
    elapsed = sum(sum(row[-1] for row in schedule[i % len(schedule)]) for i in range(ticks))
    assert sum(actual) == sum(state) + elapsed

    # Check the final transition at the largest legal horizon without
    # simulating the intervening ticks or passing them to direct.
    end = 10**15
    assert generate(seed, end) == (state, schedule, end)
    prior = account(*source, end - 1)
    final = account(*source, end)
    assert generic(prior, (schedule[(end - 1) % len(schedule)],), 1) == final
    assert all(v.bit_length() <= 66 for v in final)
    return len(schedule), schedule[0][3][0], schedule[0][5][1]


def main():
    hand_example()
    rng = Random(32179)
    coverage = set()
    for trial in range(270):
        seed = rng.randrange(-(1 << 90), 1 << 90)
        period = len(generate(seed, 0)[1])
        ticks = (0, 1, 2, period - 1, period, period + 1, 3 * period,
                 rng.randint(1, 80), rng.randint(1, 80))[trial % 9]
        coverage.add(validate(seed, ticks))
    assert {n for n, _, _ in coverage} == set(range(6, 11))
    assert {(a, seek) for _, a, seek in coverage} == {(0, 0), (1, 0), (0, 1), (1, 1)}
    for seed in (0, -1, 2**700, -(2**1024) - 99, "preview", b"clip"):
        validate(seed, 53)
    print("All checks passed.")


if __name__ == "__main__":
    main()
