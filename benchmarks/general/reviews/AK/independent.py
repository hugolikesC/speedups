"""Per-symbol transition reuse. Use --compare with the reviewed module on PYTHONPATH."""

from dataclasses import dataclass
from itertools import product
from random import Random
import sys


def plain(step, control, data):
    total = 0
    out = bytearray()
    for x in data:
        control, delta, part = step(control, x)
        total += delta
        out.extend(part)
    return (control, total, bytes(out)), None


@dataclass
class Counts:
    visits: int = 0
    calls: int = 0
    checks: int = 0
    filled: int = 0
    peak_bytes: int = 0
    extended: int = 0


def execute(driver, step, initial, data, reuse):
    """Wrap a driver that executes an ordered subsequence of actual transitions."""
    slots = [None] * 256 if reuse else None
    stats = Counts()
    retained = 0

    def transition(q, x):
        nonlocal retained
        stats.visits += 1
        if reuse:
            old = slots[x]
            if old is not None:
                stats.checks += 1
                if old[0] == q:
                    stats.extended += len(old[1][2])
                    return old[1]
                retained -= len(old[1][2])
            else:
                stats.filled += 1
        answer = step(q, x)
        stats.calls += 1
        stats.extended += len(answer[2])
        if reuse:
            slots[x] = (q, answer)
            retained += len(answer[2])
            stats.peak_bytes = max(stats.peak_bytes, retained)
        return answer

    result, driver_work = driver(transition, initial, data)
    if reuse:
        assert stats.visits == stats.checks + stats.filled
        slots.clear()
    if driver_work is None:
        assert stats.visits == len(data)
        assert stats.extended == len(result[2])
    else:
        assert stats.visits == driver_work.calls
        assert stats.extended + driver_work.replay == len(result[2])
    return result, stats, driver_work


def palette(banks):
    """Indexed raster with 255 advancing the palette and no pixel at that byte."""
    def draw(bank, x):
        if x == 255:
            return (bank + 1) % banks, 0, b""
        r, g, b = (x + 19 * bank) % 256, (x * 3 + bank) % 256, 255 - x
        return bank, r - b, bytes((r, g, b))
    return draw


def indexed(driver, step, banks, data):
    """Stronger comparator when the complete control is a small integer."""
    slots = [None] * (256 * banks)
    calls = retained = 0

    def transition(q, x):
        nonlocal calls, retained
        i = q * 256 + x
        answer = slots[i]
        if answer is None:
            answer = slots[i] = step(q, x)
            calls += 1
            retained += len(answer[2])
        return answer

    result, _ = driver(transition, 0, data)
    slots.clear()
    return result, calls, retained


def inputs():
    rng = Random(1)
    noise = bytes(int(64 * rng.random()) for _ in range(8192))
    bands = b"\xff\x07" * 4096
    yield "texture", 2, noise
    yield "bands", 2, bands
    yield "mixed", 2, bands + noise
    yield "eight", 8, bands
    yield "nine", 9, bands
    yield "ramp", 2, (bytes(range(64)) + b"\xff") * 128
    yield "tiny", 2, bytes(range(12))


def compare(skip, step, initial, data, saved, label=None):
    expected, _ = plain(step, initial, data)
    cached, memo, _ = execute(plain, step, initial, data, True)
    assert expected == cached
    saved.append((cached, expected))
    if skip is None:
        if label:
            print(label, len(data), len(expected[2]), memo)
        return
    jumped, base, work = execute(skip, step, initial, data, False)
    combined, both, hybrid_work = execute(skip, step, initial, data, True)
    assert expected == jumped == combined
    assert work == hybrid_work
    assert both.calls <= min(base.calls, memo.calls)
    saved.extend(((jumped, expected), (combined, expected)))
    if label:
        print(label, "N", len(data), "L", len(expected[2]))
        print("  memo", memo, "\n  both", both, "\n  jump", work)


def check_deletions():
    # Independent oracle for the run count in each symbol's control sequence.
    def runs(word):
        last = [None, None]
        count = 0
        for x, q in word:
            count += last[x] != q
            last[x] = q
        return count

    for word in product(((0, 0), (0, 1), (1, 0), (1, 1)), repeat=5):
        limit = runs(word)
        for mask in range(32):
            assert runs(v for i, v in enumerate(word) if mask >> i & 1) <= limit


@dataclass(frozen=True)
class Control:
    bit: int
    __hash__ = None


def check_boundaries(skip, saved):
    for table in product((0, 1), repeat=4):
        def step(q, x):
            bit = table[q.bit * 2 + (x & 1)]
            part = bytes((q.bit, x)) if bit else bytes((x,)) * (x % 3)
            return Control(bit), x - 2 * q.bit, part

        for cut in (0, 1, 15, 16, 17, 255, 256, 257, 1023, 1024, 1025):
            data = (b"\x01\x00" * 513)[:cut] + b"\x03" + bytes(range(17)) * 16
            compare(skip, step, Control(0), data, saved)
    compare(skip, palette(2), 0, b"", saved)


def check_equality(skip):
    # Probe a contract boundary separately from the tests with total equality.
    @dataclass(frozen=True)
    class Link:
        rest: object

    a = b = None
    for _ in range(1500):
        a, b = Link(a), Link(b)

    def step(q, x):
        return b, 1, b"x"

    data = bytes(256)
    assert plain(step, a, data)[0][1:] == (256, b"x" * 256)
    try:
        skip(step, a, data)
    except RecursionError:
        print("deep equality raised RecursionError")
    else:
        print("deep equality completed")


def main(skip=None):
    saved = []
    check_deletions()
    for name, banks, data in inputs():
        step = palette(banks)
        compare(skip, step, 0, data, saved, name)
        result, calls, retained = indexed(plain, step, banks, data)
        assert result == saved[-1][1]
        if skip is not None:
            assert indexed(skip, step, banks, data) == (result, calls, retained)
        print("  indexed slots/calls/fragment bytes", 256 * banks, calls, retained)
    check_boundaries(skip, saved)
    for value, expected in saved:
        assert value == expected and type(value[2]) is bytes
    print("OK", len(saved), "saved replies and 32768 deletion checks")
    if skip is not None:
        check_equality(skip)


if __name__ == "__main__":
    if "--compare" in sys.argv:
        from experiment import jump
        main(jump)
    else:
        main()
