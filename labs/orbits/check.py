#!/usr/bin/env python3
"""Deterministic differential and composition checks for the three APIs."""

from __future__ import annotations

import json
from itertools import groupby
from random import Random

if __package__:
    from .lowbits import DigitMap
    from .orbit import HALF_TRIPLE, simulate, valuation_runs
    from .packed import Stats, scan
else:
    from lowbits import DigitMap
    from orbit import HALF_TRIPLE, simulate, valuation_runs
    from packed import Stats, scan


def expect_error(kind, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except kind:
        return
    raise AssertionError((fn.__name__, kind))


def literal_stats(bits, zero, one):
    scores = [0]
    for bit in bits:
        scores.append(scores[-1] + (one if bit else zero))
    lo, hi = min(scores), max(scores)
    return Stats(len(bits), sum(bits), len(list(groupby(bits))),
                 bits[0] if bits else None, bits[-1] if bits else None,
                 lo, scores.index(lo), hi, scores.index(hi), zero, one)


def packed_word(bits):
    out = bytearray((len(bits) + 7) // 8)
    for i, bit in enumerate(bits):
        out[i // 8] |= bit << (i % 8)
    return bytes(out)


def test_packed(rng):
    tests = 0
    for zero, one in [(2, -1), (0, 0), (-5, 7), (8, 2), (-2, -7), (0, 3)]:
        for count in range(9):
            for x in range(1 << count):
                bits = [(x >> i) & 1 for i in range(count)]
                # Deliberately set all padding and an extra trailing byte.
                raw = bytes((x | ((255 << count) & 255), 255))
                result = scan(raw, count, zero=zero, one=one)
                assert result == literal_stats(bits, zero, one)
                assert result.one_runs == sum(k for k, _ in groupby(bits))
                assert result.zero_runs == sum(1-k for k, _ in groupby(bits))
                tests += 1
        for _ in range(40):
            bits = [rng.randrange(2) for _ in range(rng.randrange(1200))]
            k, l = sorted((rng.randrange(len(bits)+1), rng.randrange(len(bits)+1)))
            pieces = bits[:k], bits[k:l], bits[l:]
            a, b, c = [scan(packed_word(p), len(p), zero=zero, one=one) for p in pieces]
            expected = literal_stats(bits, zero, one)
            assert a.then(b).then(c) == a.then(b.then(c)) == expected
            assert scan(packed_word(bits), len(bits), zero=zero, one=one) == expected
            tests += 1
    return tests


def test_tables():
    total = 0
    # Exercise all table entries with an arithmetic oracle that uses no shifts.
    for width in (8, 16):
        table = HALF_TRIPLE._word if width == 16 else HALF_TRIPLE._byte
        assert len(table) == 1 << width
        for r, (endpoint, code) in enumerate(table):
            x = r
            expected = 0
            for i in range(width):
                expected += (x % 2) * (2 ** i)
                x = (3 * x) // 2
            assert endpoint == x
            assert (code if width == 8 else int.from_bytes(code, "little")) == expected
            total += 1
    return total


def test_maps(rng):
    tests = 0
    for bits in (1, 2, 4, 8):
        base = 1 << bits
        rules = [DigitMap.affine(base+3, bits, 13),
                 DigitMap(bits, 0, [rng.randrange(19) for _ in range(base)]),
                 DigitMap(bits, 1, [0] * base),
                 DigitMap(bits, base, list(range(base))),
                 DigitMap(bits, base+1, [rng.randrange(5*base) for _ in range(base)]),
                 DigitMap.affine(-base-3, bits, -7),
                 DigitMap(bits, 1-base, [rng.randrange(-base, base) for _ in range(base)])]
        for index, rule in enumerate(rules):
            for _ in range(42):
                n = rng.randrange(0, 512)
                seed = rng.getrandbits(rng.choice((1, 32, 93, 521, 4103)))
                if rng.randrange(2):
                    seed = -seed
                x = seed
                digits = []
                for step in range(n):
                    q, d = divmod(x, base)
                    digits.append(d)
                    if index == 0:
                        x = ((base + 3) * x + 13) // base
                    elif index == 5:
                        x = ((-base - 3) * x - 7) // base
                    else:
                        x = q * rule.multiplier + rule.tails[d]
                width = 16 if index in (0, 5) and tests % 2 else 8
                leaf = rng.choice((1, 31, 128, 512, 2048))
                out = rule.run(seed, n, width=width, leaf=leaf)
                assert out.endpoint == rule.advance(seed, n, width=width, leaf=leaf) == x
                assert list(out) == digits
                assert len(out.data) == (n * bits + 7) // 8
                if digits:
                    assert out[-1] == digits[-1] and out[0] == digits[0]
                    assert out[n//2] == digits[n//2]
                expect_error(IndexError, out.__getitem__, n)
                # A separate check of the lifting identity on high digits.
                high = rng.getrandbits(127)
                lift = rule.run(seed + (high << (bits*n)), n, width=width, leaf=leaf)
                assert lift.data == out.data
                assert lift.endpoint == x + high * rule.multiplier ** n
                tests += 1
    return tests


def test_one(seed, n, leaf=512):
    x = seed
    bits = []
    expected_runs = []
    for _ in range(n):
        d = x % 2
        bits.append(d)
        x = 3 * x // 2
        if not expected_runs or expected_runs[-1][0] != d:
            expected_runs.append([d, 0, x])
        expected_runs[-1][1] += 1
        expected_runs[-1][2] = x
    expected = literal_stats(bits, 2, -1)
    block = simulate(seed, n, leaf=leaf)
    assert block == simulate(seed, n, width=16, leaf=leaf)
    assert block == simulate(seed, n, engine="literal")
    assert block == simulate(seed, n, engine="runs")
    assert block.endpoint == x and block.seed == seed
    assert block.packed() == packed_word(bits)
    assert block.stats() == expected
    assert block.even == bits.count(0) and block.odd == bits.count(1)
    assert block.score == sum(2 if d == 0 else -1 for d in bits)
    assert block.even_runs == sum(1 for k, _ in groupby(bits) if not k)
    assert block.odd_runs == sum(1 for k, _ in groupby(bits) if k)
    assert [list(r) for r in valuation_runs(seed, n)] == expected_runs
    first = simulate(seed, n//3)
    middle = simulate(first.endpoint, n//2, engine="runs")
    last = simulate(middle.endpoint, n-first.rounds-middle.rounds, width=16)
    assert first.then(middle).then(last) == first.then(middle.then(last)) == block


def test_orbit(rng):
    tests = 0
    for seed in range(64):
        for n in (0, 1, 2, 7, 8, 9, 15, 16, 17, 31, 67):
            test_one(seed, n, 8)
            tests += 1
    for j in (2, 7, 8, 15, 16, 31, 63, 64, 65, 128, 513, 2049):
        for bit in (0, 1):
            seed = (7 << j) + bit
            for n in (j-1, j, j+1, j+64):
                test_one(seed, n)
                tests += 1
    for _ in range(140):
        seed = rng.getrandbits(rng.choice((7, 128, 2048)))
        n = rng.choice((127, 255, 511, 512, 513, 1023, 1024, 1025, 4099))
        test_one(seed, n, leaf=rng.choice((16, 64, 511, 512, 2048)))
        tests += 1
    return tests


def test_errors():
    expect_error(TypeError, simulate, True, 10)
    expect_error(ValueError, simulate, -1, 10)
    expect_error(ValueError, simulate, 1, -10)
    expect_error(ValueError, simulate, 1, 10, engine="unknown")
    expect_error(ValueError, simulate, 1, 10, width=12)
    expect_error(ValueError, simulate, 1, 10, leaf=0)
    expect_error(ValueError, simulate(1, 3).then, simulate(2, 3))
    expect_error(ValueError, DigitMap, 1, 4, (1,))
    expect_error(TypeError, DigitMap, 2, 4, (1, 1, 2, 1.5))
    expect_error(ValueError, DigitMap.affine, 3, 3)
    expect_error(TypeError, DigitMap.affine, 3, 1, True)
    expect_error(ValueError, scan, bytes((255,)), 9)
    expect_error(TypeError, scan, "bits")
    expect_error(ValueError, scan(b"").then, scan(b"", one=2))


def main():
    if not __debug__:
        raise SystemExit("Run without -O to keep differential assertions enabled.")
    rng = Random(703471)
    report = dict(complete_table_rows=test_tables(),
                  packed_prefix_examples=test_packed(rng),
                  low_digit_map_examples=test_maps(rng),
                  orbit_examples=test_orbit(rng))
    test_errors()
    print(json.dumps(dict(status="passed", **report), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
