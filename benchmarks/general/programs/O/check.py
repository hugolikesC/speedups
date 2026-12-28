"""Differential checks for the byte-column trial. Run python3 -B check.py."""

from itertools import product
from random import Random

import trial


def legal(value, depth=0):
    assert depth <= 12
    kind = type(value)
    if kind is tuple:
        for part in value:
            legal(part, depth + 1)
    elif kind is str:
        assert value.isascii()
    elif kind is int:
        assert value.bit_length() <= 256
    else:
        assert kind in (bytes, bool, type(None))


def reference(block):
    kind, settings, columns = block
    n = len(columns[0])
    assert all(type(col) is bytes and len(col) == n for col in columns)
    out = bytearray(n)
    for i in range(n):
        if kind == "meeting":
            # Test every hour directly. Two people must each attend both halves.
            for j in range(7):
                interval = 3 << j
                if columns[3][i] & interval == interval:
                    count = sum(col[i] & interval == interval for col in columns[:3])
                    if count >= 2:
                        out[i] |= 1 << j
        elif kind == "stencil":
            out[i] = columns[int(columns[2][i] >= settings)][i]
        elif kind == "rate":
            base, weight_step, zone_fee, extras = settings
            weight, distance, service = columns
            bands, _ = divmod(distance[i], 32)
            out[i] = sum((base, weight[i] // weight_step, zone_fee * bands, extras[service[i]]))
        elif kind == "switches":
            a, b = columns
            out[i] = (a[i] & ~b[i]) | (b[i] & ~a[i])
        else:
            raise ValueError(kind)
    return bytes(out)


def verify(payload):
    legal(payload)
    expected = tuple(map(reference, payload))
    saved = []
    for method in (trial.strong, trial.optimized, trial.direct):
        result = method(payload)
        legal(result)
        assert result == expected, method.__name__
        assert type(result) is tuple and all(type(row) is bytes for row in result)
        saved.append(result)
        assert method(payload[::-1]) == expected[::-1]
    assert all(result == expected for result in saved)
    for block, row in zip(payload, expected):
        op, columns = trial._prepare(*block)
        assert bytes(map(op, *columns)) == row
    return expected


def boundaries():
    yield ()
    # Include trailing zeros, the transition to packed words, all switch
    # combinations at individual bit positions and noncontiguous stencil runs.
    rates = (3, 2, 10, (0, 2, 11, 55))  # maximum possible sum exactly 255
    for n in (0, 1, 2, 7, 31, 32, 33, 63, 64, 65, 255, 256, 257):
        black, white = bytes(n), b"\xff" * n
        ramp = bytes(i % 256 for i in range(n))
        stripe = bytes(255 * (i % 2) for i in range(n))
        yield (
            ("rate", rates, (white, white, b"\x03" * n)),
            ("rate", rates, (stripe, stripe, bytes(x & 3 for x in stripe))),
            ("meeting", None, (white, white, black, white)),
            ("switches", None, (white, white)),
            ("switches", None, (black, stripe)),
            ("stencil", 256, (ramp, stripe, white)),
            ("stencil", 0, (ramp, stripe, black)),
            ("stencil", 128, (white, black, stripe)),
            ("stencil", 128, (white, black, ramp)),
        )

    # Enumerate the full two-bit availability truth table at every start.
    rows = [tuple(x << j for x in record) for j in range(7)
            for record in product(range(4), repeat=4)]
    yield (("meeting", None, tuple(map(bytes, zip(*rows)))),)
    # Last bit of a day followed by first bit of another never makes a pair.
    edge = b"\x80\x01" * 32
    yield (("meeting", None, (edge,) * 4),)
    # Two hosts at either half-hour, but only one stays the whole hour.
    yield (("meeting", None, tuple(bytes([x]) * 48 for x in (1, 2, 3, 3))),)
    mask = bytes(40) + b"\xff" * 83 + bytes(48) + b"\xff" * 88
    yield (("stencil", 1, (bytes(len(mask)), mask[::-1], mask)),)


def random_blocks(seed):
    rng = Random(seed)
    for _ in range(12):
        n = rng.randrange(1, 320)
        a, b, c, d = (bytes(rng.randrange(256) for _ in range(n)) for _ in range(4))
        rate = (rng.randrange(10), rng.randrange(3, 12), rng.randrange(9), (0, 3, 10, 25))
        blocks = [
            ("switches", None, (a, d)),
            ("stencil", rng.randrange(257), (d, b, c)),
            ("rate", rate, (b, a, bytes(v % 4 for v in c))),
            ("meeting", None, (a, c, b, d)),
        ]
        rng.shuffle(blocks)
        yield tuple(blocks + blocks[:1])


def main():
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    prior = {}
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        for name, job in jobs.items():
            expected = verify(job)
            assert job and all(data for data in expected)
            assert len(repr(job)) < 2**20 and len(repr(expected)) < 2**20
            if name in prior:
                before, answers = prior[name]
                assert job != before and expected != answers
            prior[name] = job, expected
            print(seed, name, len(expected), "blocks,", sum(map(len, expected)), "output bytes")
        for job in random_blocks(seed):
            verify(job)
    for job in boundaries():
        verify(job)
    print("All ordered outputs, scalar formulas and boundary cases passed.")


if __name__ == "__main__":
    main()
