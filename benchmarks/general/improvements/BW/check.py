"""Compare complete Boolean replies on trusted, reviewed Python modules."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations
from random import Random
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(label, job, methods):
    expected = None
    for name, method in methods:
        result = method(job)
        if type(result) is not tuple or len(result) != len(job[2]):
            raise AssertionError((label, name, "shape", type(result), len(job[2])))
        if expected is None:
            expected = result
        for i, answer in enumerate(result):
            if type(answer) is not bool or answer is not expected[i]:
                raise AssertionError((label, name, i, expected[i], answer, job[2][i]))
    return len(expected)


def targeted():
    # Distinct records with a stable late field. The source IDs share low bits.
    records = []
    for i in range(128):
        field = b"A" if i % 2 else b"B"
        frame = b"|F%03d|" % i + b"cell|" * 240 + field + b"|"
        records.append((64 * (i % 2), frame))
    yield "late fields", ("codes", (b"A", b"B"), tuple(records))

    high = 1 << 255
    capacities = tuple(high | (1 << j) for j in range(96))
    orders = tuple((0, capacities[94 + i % 2]) for i in range(128))
    yield "shared highest bit", ("stations", capacities, orders)

    # Every reference shares the last four bytes in little-endian order.
    patterns = tuple(int.from_bytes(bytes([i]) * 4, "little") for i in range(128))
    rejected = tuple((0, int.from_bytes(bytes([i]) * 6, "little"))
                     for i in range(128, 256))
    yield "two equal bytes", ("marks", patterns, rejected)
    # Each of the four high bytes now agrees with every reference. The
    # differing low bytes require at least five bit changes to any pattern.
    hostile = tuple((0, int.from_bytes(bytes([128 + i, 129, 130, 131]), "little"))
                    for i in range(128))
    yield "four equal bytes", ("marks", patterns, hostile)
    cases = []
    for positions in combinations(range(8), 4):
        flips = sum(128 << (8 * j) for j in positions)
        cases.append((-1, patterns[127] ^ flips))
        cases.append((-1, patterns[11] ^ flips ^ (1 << 62)))
    yield "four byte positions", ("marks", patterns, tuple(cases))
    groups = tuple(int.from_bytes(bytes([i]) * 4 + bytes([i % 4]) * 4, "little")
                   for i in reversed(range(128)))
    # Only one group survives and the final pattern is the integer zero.
    partial = tuple((1, mark ^ 0x80808080) for mark in groups[-48:])
    yield "partial survivor set", ("marks", groups, partial)


def edges():
    for kind, value in (("codes", b"|a|"), ("stations", 0), ("marks", 0)):
        yield kind + " empty", (kind, (), ())
        yield kind + " no rules", (kind, (), ((0, value),))
        rule = b"a" if kind == "codes" else value
        yield kind + " no events", (kind, (rule,), ())
        yield kind + " single", (kind, (rule,), ((5, value),))
    fields = (b"|", b"||", b"|abc|", b"|cd|", b"|a|b|", b"|||ab||",
              b"|ab\x00|", b"|\x00|", b"|abc|\xff|", b"|aab|d|")
    yield "field boundaries", ("codes", (b"ab", b"ab", b"\0", b"\xff"),
                               tuple((-2, x) for x in fields * 2))
    long = b"|" + b"abc|" * 400
    shifted = (long + b"A|", b"|A|", long + b"AB|", b"|X" + long + b"A|",
               long + b"B|", b"|AB|", long + b"X|A|")
    yield "stale offsets", ("codes", (b"A", b"B"), tuple((37, x) for x in shifted))
    high = 1 << 255
    masks = (0, 1, high, high | 1, high | 2, high | 3, (1 << 256) - 1)
    yield "mask limits", ("stations", (0, high | 1, 2, 2),
                          tuple((-1, m) for m in masks * 3))
    yield "zero capability", ("stations", (0, 0), ((1, 1), (1, 0)))
    top = 1 << 63
    yield "distance limits", ("marks", (0, top, top, 1, 2),
                              tuple((9, x) for x in (0, 60, 124, top, top + 15,
                                                     top + 31, 0, (1 << 64) - 1)))
    yield "short", ("marks", (1, 0, 33), ((1, 17), (1, 0xFFFF)))
    refs = tuple(i * 0x0101010101010101 for i in range(64))
    changes = (0,) * 64 + (refs[-1], refs[-2]) * 32
    yield "late switch", ("marks", refs, tuple((1, m) for m in changes))
    recovery = (refs[-1], refs[-2]) * 8 + (refs[15],) * 72
    yield "later reuse", ("marks", refs, tuple((1, m) for m in recovery))


def generated(seed):
    rng = Random(seed)
    sources = (-2**100, -1, 0, 64, 128, 2**100)
    for count in (2, 7, 25, 68):
        capacities = tuple(rng.getrandbits(256) for _ in range(count))
        demands = tuple((rng.choice(sources), rng.getrandbits(256) &
                         (rng.choice(capacities) if j % 2 else (1 << 256) - 1))
                        for j in range(88))
        yield "mixed masks", ("stations", capacities, demands)
        refs = tuple(rng.getrandbits(32) for _ in range(count))
        noisy = []
        for j in range(96):
            x = rng.choice(refs)
            for bit in rng.sample(range(64), j % 8):
                x ^= 1 << bit
            noisy.append((rng.choice(sources), x))
        yield "noisy marks", ("marks", refs + refs[:3], tuple(noisy))
        codes = tuple(bytes([i, 255 - i]) for i in range(count))
        frames = []
        for j in range(72):
            parts = [rng.randbytes(6).replace(b"|", b":") for _ in range(18)]
            if j % 3:
                parts[rng.randrange(len(parts))] = rng.choice(codes)
            frames.append((rng.choice(sources), b"|" + b"|".join(parts) + b"|"))
        yield "mixed fields", ("codes", codes, tuple(frames))


def main(original_path, challenge_path):
    original = load("trial", original_path)
    challenge = load("challenge", challenge_path)
    methods = (("direct", original.direct), ("strong", original.strong),
               ("optimized", original.optimized), ("competitor", challenge.competitor),
               ("improved", improved))
    total = jobs = 0
    for seed in (1, 2):
        for name, job in original.cases(seed).items():
            total += verify((seed, name), job, methods)
            jobs += 1
        for name, job in generated(seed):
            total += verify((seed, name), job, methods)
            jobs += 1
    for name, job in edges():
        total += verify(name, job, methods)
        jobs += 1
    for name, job in targeted():
        total += verify(name, job, methods)
        jobs += 1
        print(name, len(job[2]), "events checked")
    print("PASS", jobs, "jobs", total, "events per implementation")


if __name__ == "__main__":
    _, original_path, challenge_path = sys.argv
    main(original_path, challenge_path)
