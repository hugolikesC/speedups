"""Check complete quote pages against direct scoring and an exhaustive pack search."""

from math import gcd
import re

import workload


def integer(value):
    return type(value) is int and abs(value) < 2 ** 63


def reference(item):
    # Decode arithmetically and round only the required weight to whole grams.
    rest, ingredient = divmod(item, 8)
    rest, stock = divmod(rest, 4096)
    rest, printed = divmod(rest, 16)
    grams, requested = divmod(rest, 64)
    assert 1 <= grams <= 2047
    base = printed + 1
    demand = max(0, -(-(grams * (requested + 1)) // base) - stock)
    s, p, b, q = workload._PACKS[ingredient]
    # Enumerate every plausible large-pack count without the exchange bound.
    cost = min(big * q + max(0, -((big * b - demand) // s)) * p
               for big in range(-(-demand // b) + 1))
    quarters, change = divmod(cost, 25)
    rounded = 25 * (quarters + (1 if change else 0))
    unit = gcd(s, b)
    return cost, rounded, (ingredient, -(-demand // unit))


def verify(payload, label, report=False):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    requests, keys = set(), set()
    count = positive = 0
    direct = []
    for j, frame in enumerate(frames):
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        count += len(items)
        reply = []
        for item in items:
            assert integer(item) and 0 <= item < 2 ** 36
            cost, rounded, key = reference(item)
            score = workload.score(item)
            assert integer(score) and score == cost, (label, j, item, score, cost)
            value = workload.post(score)
            assert integer(value) and value == rounded, (label, j, item, value, rounded)
            reply.append(value)
            requests.add(item)
            if cost:
                positive += 1
                keys.add(key)
        direct.append(tuple(reply))
    assert 1024 <= count <= 24000
    expected = tuple(direct)
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode("ascii")) <= 1 << 20
    for j, page in enumerate(result):
        assert type(page) is tuple and all(integer(v) for v in page)
        assert page == expected[j], (label, j)
    if report:
        print(label, count, "items", len(requests), "distinct",
              positive, "purchases", len(keys), "distinct positive price inputs")
    return result, expected


def encode(code, stock, base, servings, grams):
    value = grams * 64 + (servings - 1)
    value = value * 16 + (base - 1)
    return (value * 4096 + stock) * 8 + code


def hand():
    # Input fields, exact cents, budget cents.
    examples = (
        ((0, 100, 4, 6, 600), 238, 250),
        ((0, 99, 4, 6, 600), 245, 250),
        ((0, 500, 4, 6, 600), 119, 125),
        ((0, 900, 4, 6, 600), 0, 0),
        ((0, 100, 4, 10, 600), 364, 375),
        ((0, 0, 4, 14, 600), 602, 625),
        ((6, 0, 2, 2, 350), 410, 425),
        ((0, 0, 3, 4, 301), 238, 250),
    )
    for fields, cost, rounded in examples:
        assert workload.score(encode(*fields)) == cost
        assert workload.post(cost) == rounded
    row = tuple(encode(*fields) for fields, _, _ in examples)
    answers = tuple(value for _, _, value in examples)
    frames = (((), row * 16),) * 8
    result, expected = verify(((), frames), "repeats")
    assert result == (answers * 16,) * 8
    return result, expected


def boundaries():
    items = []
    states = 0
    for code, (s, p, b, q) in enumerate(workload._PACKS):
        assert 0 < s < b and 0 < p < q and q * s < p * b
        unit = gcd(s, b)
        limit = (b // unit - 1) * (s // unit)
        states += limit
        # Both sides of each weight cut, including three extra bulk periods.
        for i in range(limit + 3 * (b // unit) + 1):
            for grams in (i * unit, i * unit + 1):
                servings = max(1, (grams + 999) // 1000)
                items.append(encode(code, 1000 * servings - grams, 1, servings, 1000))
        items.append(encode(code, 0, 1, 64, 2047))
        items.append(encode(code, 4095, 16, 1, 1))
    frames = tuple(((), tuple(items[i::9])) for i in range(9))
    print(states, "positive table entries and", len(items), "boundary requests")
    return verify(((), frames), "boundaries")


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    saved = [hand(), boundaries()]
    prior = {}
    for seed in (1, 2):
        streams = workload.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert workload.label() == name and streams == workload.cases(seed)
        for kind, payload in streams.items():
            assert payload != prior.get(kind)
            prior[kind] = payload
            result, expected = verify(payload, (seed, kind), True)
            saved.append((result, expected))
            assert workload.special(((), payload[1][:8])) == expected[:8]
    for result, expected in saved:
        assert result == expected
    print("All checks passed")


if __name__ == "__main__":
    main()
