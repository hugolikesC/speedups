"""Independent replay and certificate checks. Run with python3 -B check.py."""

from itertools import product
from random import Random

import trial


def legal(x, depth=0):
    if type(x) is tuple:
        return depth < 12 and all(legal(v, depth + 1) for v in x)
    if type(x) is str:
        return x.isascii()
    if type(x) is int:
        return x.bit_length() <= 256
    return x is None or type(x) in (bool, bytes)


def oracle(payload):
    # Row-major replay. Count arrivals by iteration and round with remainders.
    kind, cap, requests, rows = payload
    state = [v for _, v in requests]
    for row in rows:
        for i, (key, _) in enumerate(requests):
            if kind == "exposure":
                bias, scale, mask = row
                whole, rem = divmod(mask[key] * scale, 255)
                delta = bias + whole + (rem >= 128)
            elif kind == "queues":
                service, arrivals = row
                delta = sum(job == key for job in arrivals) - service
            else:
                sign, text = row
                whole, rem = divmod(len(text), key)
                delta = sign * (whole + bool(rem))
            state[i] = min(cap, max(0, state[i] + delta))
    return tuple(state)


def check(payload):
    expected = oracle(payload)
    answers = tuple(f(payload) for f in (trial.direct, trial.strong, trial.optimized))
    assert all(legal(a) and a == expected for a in answers)
    return answers, expected


def certificates():
    # Verify each claimed common state at its boundary for all starts and
    # deltas. Both extreme paths are reachable and clipping is monotone.
    choices = ((-5, -3), (-1, -1), (-2, 1), (0, 0), (0, 2), (1, 2), (3, 4))
    total = found = 0
    for n in range(5):
        for rows in product(choices, repeat=n):
            total += 1
            cut, result = trial._boundary(rows, 3, lambda r: r)
            if result is None:
                assert cut == 0
                continue
            found += 1
            assert 1 <= cut <= n
            a, b = 0, 3
            for low, high in rows[:cut]:
                a = max(0, min(3, a + low))
                b = max(0, min(3, b + high))
            assert a == b == result, (rows, cut, result)
    assert found > 0
    print(total, "interval sequences,", found, "certificates verified")


def random_jobs(rng):
    for _ in range(48):
        cap = rng.randint(1, 40)
        keys = tuple((rng.randrange(8), rng.randint(0, cap))
                     for _ in range(rng.randrange(13)))
        n = rng.randrange(85)
        yield ("exposure", cap, keys, tuple(
            (rng.randint(-30, 18), rng.randrange(30), rng.randbytes(8))
            for _ in range(n)))
        yield ("queues", cap, keys, tuple(
            (rng.randrange(6), bytes(rng.randrange(8) for _ in range(rng.randrange(13))))
            for _ in range(n)))
        widths = tuple((w + 1, x) for w, x in keys)
        yield ("wrap", cap, widths, tuple(
            (rng.choice((-1, 1)), "a" * rng.randrange(23)) for _ in range(n)))


def main():
    names = ("first", "second", "third", "adverse")
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    first = trial.cases(1)
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == names and jobs == trial.cases(seed)
        for name, payload in jobs.items():
            assert legal(payload) and len(repr(payload)) < (1 << 20)
            assert (payload == first[name]) == (seed == 1)
            saved.append(check(payload))
        for payload in random_jobs(Random(seed)):
            saved.append(check(payload))

    # Clamping after the sum instead of after each row would give 3 here.
    keys = ((0, 0), (0, 3), (0, 0))
    example = ("exposure", 3, keys, ((4, 0, b"x"), (-1, 0, b"x")))
    assert check(example)[1] == (2, 2, 2)
    for cap in (64, 65):
        payload = ("queues", cap, keys, ((0, bytes([0])),) * cap)
        check(payload)
        cut, _ = trial._boundary(payload[3], cap, lambda row: (1, 1))
        assert cut == (64 if cap == 64 else 0)
    check(("wrap", 8, ((12, 4),), ()))
    check(("queues", 1, (), ((0, b""),)))
    certificates()
    for answers, expected in saved:
        assert all(result == expected for result in answers)
    print(len(saved), "saved differential jobs and 5 edge cases passed")


if __name__ == "__main__":
    main()
