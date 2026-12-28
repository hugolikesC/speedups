"""Bounded differential checks against the original and rival programs."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from improved import _prefix, improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def repeat(pattern, n):
    return (pattern * (n // len(pattern) + 1))[:n]


def more_cases(kind, states, codes, pattern):
    # All empty, one-event and two-event histories from every state.
    small = [b""] + [bytes([a]) for a in range(codes)]
    small.extend(bytes([a, b]) for a in range(codes) for b in range(codes))
    yield "short", tuple((s, stream) for stream in small for s in range(states))

    edge = []
    for size in (15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128, 129,
                 191, 192, 193, 255, 256, 257, 511, 512, 513):
        stream = repeat(pattern, size)
        edge.append((size % states, stream))
        for at in {0, size // 2, size - 1, max(0, size - 129)}:
            edge.append((states - 1, stream[:at] + b"\0" + stream[at + 1:]))
    yield "boundaries", tuple(edge)

    # Preserve the same starting bytes but invalidate a later proposed doubling.
    damaged = []
    stream = repeat(pattern, 1025)
    for i in (0, 63, 64, 65, 127, 128, 259, 510, 767, 896, 897, 1024):
        other = bytes([1 + stream[i] % (codes - 1)])
        changed = stream[:i] + other + stream[i + 1:]
        damaged.extend((s, changed) for s in (0, states // 2, states - 1))
    yield "late changes", tuple(damaged)

    cycles = [repeat(pattern, 4096)]
    for length in (2, 5, 17, 31, 63, 64, 65):
        block = repeat(pattern, length - 1) + bytes([codes - 1])
        cycles.append(repeat(block, 721) + repeat(pattern, 289))
    cycles += [bytes([e]) * 319 for e in range(1, codes)]
    yield "persistent and mixed", tuple((s, stream) for stream in cycles
                                        for s in (states - 1, 0, states // 2))

    for seed in (1, 2):
        rng = Random(seed)
        histories = []
        for i in range(60):
            prefix = bytes(rng.randrange(1, codes) for _ in range(rng.randrange(1, 401)))
            if i % 3 == 0:
                index = rng.randrange(len(prefix))
                prefix = prefix[:index] + b"\0" + prefix[index:]
            if i % 2:
                prefix += repeat(pattern, rng.randrange(128, 384))
            histories.append((rng.randrange(states), prefix))
        yield f"mixed seed {seed}", tuple(histories + histories[::-1])

    if kind == "stock":
        # The next three earlier events force one answer in the first stream.
        # The second has a periodic region across the first probe boundary.
        rng = Random(1)
        leading = bytes(rng.randrange(1, 4) for _ in range(4000)) + bytes([3]) * 3
        yield "phase changes", tuple((s, leading + repeat(pattern, size))
                                     for size in (128, 192, 256) for s in range(states))
        pairs = bytes([1, 4, 6, 3, 2, 5, 4, 1, 3, 6, 5, 2]) * 35
        streams = [pairs, b"\x03" + pairs, b"\x04" + pairs, b"\0" + pairs, pairs + b"\x03",
                   pairs[:8] + b"\0" + pairs, pairs[:8] + b"\0\x02" + pairs,
                   pairs[:7] + b"\0" + pairs, pairs[:7] + b"\0\x05" + pairs,
                   b"\0\x01\x02\x06" + pairs,
                   pairs[:60] + b"\x01\x06" + pairs[62:], b"\x03\x06" * 190,
                   b"\x04\x01" * 190, pairs + b"\0" + pairs[-6:]]
        yield "pair guard", tuple((s, st) for s in range(states) for st in streams)


class CountRows(list):
    reads = 0

    def __getitem__(self, index):
        self.reads += 1
        return super().__getitem__(index)


def verify_prefix(original, kind, states, codes, pattern, initial, end, expected):
    rows = CountRows(original.direct((kind, tuple((s, bytes([e])) for s in range(states))))
                     for e in range(codes))
    stream = repeat(pattern, 4096)
    value = _prefix(initial, stream, end, rows)
    assert (value,) == original.direct((kind, ((initial, stream[:end]),)))
    assert rows.reads == expected, (kind, rows.reads, expected)
    print(kind, "periodic prefix", end, "events,", rows.reads, "row lookups")
    # Exercise the generic engine even for streams a suffix proof could solve.
    for length in (3, 17, 32, 63, 64, 65):
        block = bytes([1]) * (length - 1) + bytes([codes - 1])
        sample = b"\x02\0" + block * 11 + b"\x03" + pattern * 203 + b"\0\x01"
        for boundary in (2 + 3 * length, 2 + 10 * length + 1, len(sample) - 2):
            inputs = tuple((s, sample[:boundary]) for s in range(states))
            got = tuple(_prefix(s, sample, boundary, rows) for s in range(states))
            assert got == original.direct((kind, inputs)), (kind, length, boundary)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Pass the original and competitor Python files, in that order.")
    original = load("original", sys.argv[1])
    rival = load("rival", sys.argv[2])
    methods = (original.strong, original.optimized, rival.competitor, improved)
    saved = []
    jobs = histories = 0

    def compare(label, payload):
        nonlocal jobs, histories
        reference = original.direct(payload)
        assert type(reference) is tuple and all(type(x) is int for x in reference)
        for method in methods:
            actual = method(payload)
            if type(actual) is not tuple or len(actual) != len(reference):
                raise AssertionError((label, method.__name__, "reply shape"))
            for index, (a, b) in enumerate(zip(actual, reference)):
                if type(a) is not type(b) or a != b:
                    raise AssertionError((label, method.__name__, index, a, b, payload[1][index]))
            saved.append((actual, reference))
        jobs += 1
        histories += len(reference)

    for seed in (1, 2):
        for label, payload in original.cases(seed).items():
            compare((seed, label), payload)
    for kind, states, codes, pattern, initial, end, reads in (
            ("stock", 13, 7, bytes([1, 2, 6]), 12, 3968, 8),
            ("wrap", 25, 13, bytes([7]), 0, 3968, 4),
            ("sensor", 16, 17, bytes([8]), 0, 4096, 6)):
        compare((kind, "empty job"), (kind, ()))
        for label, histories_in_job in more_cases(kind, states, codes, pattern):
            compare((kind, label), (kind, histories_in_job))
        verify_prefix(original, kind, states, codes, pattern, initial, end, reads)
    assert all(result == expected for result, expected in saved)
    print("Full replies agree for", jobs, "jobs and", histories, "histories")


if __name__ == "__main__":
    main()
