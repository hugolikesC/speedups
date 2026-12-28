"""Compare whole ordered results using the two inspected sources."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def boundaries():
    for n in (0, 1, 2, 7, 8, 15, 16, 31, 32, 33, 511, 512, 513):
        a = bytes(i % 256 for i in range(n))
        b = bytes(255 - v for v in a)
        zero = bytes(n)
        ones = b"\xff" * n
        for cut in (0, 1, 128, 255, 256):
            yield "stencil", cut, (a, b, b)
        yield "stencil", 115, (b, b, a)
        for side in (0, 255):
            mask = bytearray([side]) * n
            yield "stencil", 80, (b, a, bytes(mask))
            for i in (n//3, n//3+2, n//3+4):
                if i < n:
                    mask[i] ^= 255
                    yield "stencil", 80, (b, a, bytes(mask))
        yield "rate", (0, 1, 0, (0,)), (b, a, zero)
        yield "rate", (255, 256, 0, (0,)), (b, a, zero)
        yield "rate", (9, 256, 0, (5, 7)), (b, a, bytes(i & 1 for i in a))
        yield "rate", (0, 256, 36, (3,)), (a, ones, zero)
        yield "rate", (3, 1 << 65, 1, (2, 3)), (a, b, bytes(i & 1 for i in b))
        yield "rate", (0, 2, 0, (128,)), (ones, a, zero)
        yield "rate", (9, 3, 10, (91,)), (ones, ones, zero)
        for hosts in ((a, a, b), (a, b, a), (b, a, a), (a, b, ones)):
            yield "meeting", None, hosts + (ones,)
            yield "meeting", None, hosts + (zero,)
        for pair in ((a, b), (a, a), (a, b), (b, a), (b, zero), (b, ones)):
            yield "switches", None, pair


def tables():
    a = bytes(range(256))
    b = a[::-1]
    fees = tuple(i % 43 for i in range(256))
    for step in range(2, 257):
        yield "rate", (9, step, 8, fees), (a, b, a)
    for cut in range(257):
        yield "stencil", cut, (a, b, a)
    yield "meeting", None, (a, a, b, b"\xff"*256)
    # All patterns of host and room attendance at each hour position.
    cols = [bytearray() for _ in range(4)]
    for shift in range(7):
        for row in product(range(4), repeat=4):
            for target, bits in zip(cols, row):
                target.append(bits << shift)
    yield "meeting", None, tuple(map(bytes, cols))
    yield "meeting", None, (b"\x80\x01",) * 4


def batches(adverse):
    n = 512
    a = bytes(range(256)) * 2
    b = a[::-1]
    c = bytes((i * 7) % 256 for i in a)
    bank = a
    for j in range(12):
        # A changing last byte invalidates otherwise shared first operands.
        first = a[:-1] + bytes((j,)) if adverse else a
        alpha = b"\0\xff\0" + bytes((i + 13*j) % 256 for i in range(n-5)) + b"\xff\0"
        service = bytes((i+j) % 16 for i in a)
        room = bytes((i+j) % 256 for i in c)
        nxt = first if adverse else bytes(i ^ (j+1) for i in a)
        yield "stencil", 128, (first, b, alpha)
        yield "rate", (4, 3, 4, tuple(range(16))), (first, b, service)
        yield "meeting", None, (first, b, c, room)
        prior = a[:-1] + bytes((128+j,)) if adverse else bank
        yield "switches", None, (prior, nxt)
        bank = nxt


def aliases():
    # The raw suffixes differ at every position, but the last unary map
    # discards every change. Fees differ between tiers, not within a tier.
    a = bytes(range(256)) * 2
    b = a[::-1]
    c = b"\xff" * len(a)
    fees = tuple(i // 16 for i in range(256))
    for j in range(12):
        alpha = bytes(i ^ j for i in a)
        yield "stencil", 128, (a, b, alpha)
        yield "rate", (3, 4, 2, fees), (a, b, alpha)
        # Mandatory low pair, with optional isolated bits at 3, 5 and 7.
        free = 3 | ((j & 1) << 3) | ((j & 2) << 4) | ((j & 4) << 5)
        yield "meeting", None, (a, b, c, bytes((free,)) * len(a))


def main():
    _, trial_path, rival_path = argv
    trial = load("original_trial", trial_path)
    rival = load("independent_rival", rival_path)
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    failures = []

    def compare(name, payload, stride=0):
        expected = trial.direct(payload)
        print(name, "blocks", len(payload), "positions", sum(map(len, expected)))
        if stride:
            changed = sum(a != b for a, b in zip(payload, payload[stride:]))
            replies = sum(a != b for a, b in zip(expected, expected[stride:]))
            print("same-kind transitions with changed inputs", changed,
                  "changed replies", replies)
        saved = []
        for method in methods:
            try:
                got = method(payload)
                if type(got) is not tuple or len(got) != len(expected):
                    raise AssertionError("reply shape")
                for i, (actual, want) in enumerate(zip(got, expected)):
                    if type(actual) is not bytes or actual != want:
                        raise AssertionError((i, payload[i][0], "wrong column"))
                saved.append(got)
            except Exception as error:
                failures.append((name, method.__name__, repr(error)))
        if improved(()) != () or any(result != expected for result in saved):
            failures.append((name, "saved replies", "disagreement"))

    compare("empty", ())
    for seed in (1, 2):
        cases = trial.cases(seed)
        for key, payload in cases.items():
            compare((seed, key), payload)
        mixed = tuple(block for payload in cases.values() for block in payload)
        compare((seed, "interleaved repeats"), mixed + mixed[::-1])
    compare("boundaries", tuple(boundaries()))
    compare("tables", tuple(tables()))
    compare("shared prefixes", tuple(batches(False)), 4)
    compare("equal projections", tuple(aliases()), 3)
    compare("late changes", tuple(batches(True)), 4)
    if failures:
        raise AssertionError(failures)
    print("PASS")


if __name__ == "__main__":
    main()
