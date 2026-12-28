"""Independent action oracle, exhaustive small transition maps and boundaries."""

from itertools import product
from random import Random

import trial


def restricted(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for child in x:
            restricted(child, depth + 1)
    elif type(x) is str:
        assert x.isascii()
    elif type(x) is int:
        assert x.bit_length() <= 256
    else:
        assert type(x) in (bytes, bool, type(None))


def oracle(payload):
    tag, limit, state, groups = payload
    dirs = ((1, 0), (0, 1), (-1, 0), (0, -1))
    total, answers = 0, []
    for copies, word in groups:
        for _ in range(copies):
            for item in word:
                if tag == "pack":
                    if item > limit - state:
                        total += 1
                        state = 0
                    state += item
                elif tag == "route":
                    for delay in range(limit):
                        worker = (state + delay) % limit
                        if (item >> worker) & 1:
                            total += delay != 0
                            state = (worker + 1) % limit
                            break
                else:
                    x, y, dx, dy = state
                    index = dirs.index((dx, dy))
                    if item == ord("F"):
                        nx, ny = x + dx, y + dy
                        if min(nx, ny) < 0 or max(nx, ny) >= limit:
                            total += 1
                            index = (index + 2) % 4
                        x += dirs[index][0]
                        y += dirs[index][1]
                    else:
                        index = (index + (1 if item == ord("L") else -1)) % 4
                    state = (x, y, *dirs[index])
        answers.append((state, total))
    return tuple(answers)


def verify(payload):
    restricted(payload)
    original = repr(payload)
    assert len(original) < 1 << 20
    expected = oracle(payload)
    held = []
    for method in (trial.optimized, trial.strong, trial.direct, trial.optimized):
        answer = method(payload)
        restricted(answer)
        assert answer == expected
        held.append(answer)
    assert len(repr(expected)) < 1 << 20 and repr(payload) == original
    return held, expected


def check_maps():
    # All deterministic maps on four states, including a transient then a cycle.
    def scan(mapping, state, word):
        score = 0
        for _ in word:
            score += state * 7 + 1
            state = mapping[state]
        return state, score

    for mapping in product(range(4), repeat=4):
        for count in (0, 1, 5, 6, 7, 17, 50, 129):
            s, gain = scan(mapping, 0, b"x" * count)
            for repeat in (trial._tabulate, trial._jump):
                assert repeat(scan, mapping, 0, 37, count, b"x") == (s, gain + 37)


def extra(seed):
    choose = Random(seed).randrange
    for _ in range(24):
        q = choose(2, 10)
        batches = tuple((choose(60), bytes(choose(1, q + 1) for _ in range(choose(9))))
                        for _ in range(3))
        verify(("pack", q, choose(q + 1), batches))
        turns = tuple((choose(50), bytes(b"FLRF"[choose(4)] for _ in range(choose(8))))
                      for _ in range(3))
        verify(("patrol", q, (choose(q), choose(q), 0, -1), turns))
        rosters = tuple((choose(50), tuple(choose(1, 1 << q) for _ in range(choose(7))))
                        for _ in range(3))
        verify(("route", q, choose(q), rosters))


def main():
    names = trial.label()
    assert type(names) is tuple and len(set(names)) == len(names) == 4
    assert all(type(n) is str and n.isascii() and 0 < len(n) <= 80 for n in names)
    saved = []
    for seed in (1, 2):
        samples = trial.cases(seed)
        assert tuple(samples) == ("first", "second", "third", "adverse")
        assert trial.cases(seed) == samples
        if seed == 1:
            first = samples
        else:
            assert all(first[k] != samples[k] for k in samples)
        saved.extend(verify(p) for p in samples.values())
        extra(seed)
    check_maps()
    verify(("pack", 10, 0, ()))
    verify(("route", 1, 0, ((0, (1,)), (33, (1, 1)))))
    for n in (trial._LIMIT - 1, trial._LIMIT, trial._LIMIT + 1):
        verify(("pack", n, 1, ((4 * n + 1, b"\x01"), (n, b"\x01"))))
    assert all(all(a == expected for a in held) for held, expected in saved)
    print("All jobs, ordering, saved results, extra workloads and 256 maps passed.")


if __name__ == "__main__":
    main()
