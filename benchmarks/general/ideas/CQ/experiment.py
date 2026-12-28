"""Reuse pure calls on bytes spans before building their arguments."""

from collections import OrderedDict
from dataclasses import dataclass
from functools import lru_cache
from json import dumps, loads
from random import Random
from struct import Struct, iter_unpack, pack
from textwrap import wrap


BANK_SIZE = 31
CAPACITY = 2 * BANK_SIZE
MIN_KEY, MAX_KEY = 64, 8192
MISS_LIMIT, BYPASS = 16, 64
word = Struct("<Q").unpack_from


def direct(fn, source, spans):
    return [fn(source[left:right]) for left, right in spans]


@dataclass(slots=True)
class Meter:
    probes: int = 0
    reads: int = 0
    checks: int = 0
    check_bytes: int = 0
    same_position: int = 0
    promoted: int = 0
    installed: int = 0
    evicted: int = 0
    oldest: int = 0
    rotations: int = 0
    paused: int = 0
    live_bytes: int = 0
    peak_bytes: int = 0


def reuse(fn, meter=None, *, rotate=True):
    """Replace direct(fn, source, spans) with run(source, spans) for pure fn."""
    protected, trial = OrderedDict(), OrderedDict()
    banks = protected, trial
    shifts = [0] * 64
    misses = skip = 0

    def insert(bank, tag, entry):
        old = bank.pop(tag, None)
        if old is None and len(bank) == BANK_SIZE:
            _, old = bank.popitem(last=False)
            if meter:
                meter.oldest += 1
        if meter:
            if old is not None:
                meter.evicted += 1
                meter.live_bytes -= len(old[2])
            meter.peak_bytes = max(meter.peak_bytes, meter.live_bytes)
        bank[tag] = entry

    def run(source, spans):
        nonlocal misses, skip
        batch = object()  # identity without keeping the source alive
        out = []
        for left, right in spans:
            n = right - left
            if not MIN_KEY <= n <= MAX_KEY:
                out.append(fn(source[left:right]))
                continue
            if skip:
                skip -= 1
                if meter:
                    meter.paused += 1
                out.append(fn(source[left:right]))
                continue

            # Read two interior words without slicing. Tags only locate candidates.
            q = (n - 8) // 3
            shift = shifts[n & 63]
            tag = (n, word(source, left + q + shift)[0],
                   word(source, right - q - 8 + shift)[0])
            rejected = False
            if meter:
                meter.probes += 1
            for bank in banks:
                entry = bank.get(tag)
                if meter:
                    meter.reads += 1
                if entry is None:
                    continue
                if entry[0] is batch and entry[1] == left:
                    if meter:
                        meter.same_position += 1
                else:
                    if meter:
                        meter.checks += 1
                        meter.check_bytes += n
                    if not source.startswith(entry[2], left, right):
                        rejected = True
                        continue
                    entry[0], entry[1] = batch, left
                if bank is trial:
                    del trial[tag]
                    insert(protected, tag, entry)
                    if meter:
                        meter.promoted += 1
                else:
                    protected.move_to_end(tag)
                out.append(entry[3])
                misses = 0
                break
            else:
                if rejected and rotate:
                    # Change the next probe, without sweeping or rekeying old entries.
                    shifts[n & 63] = (shift + 8) % 24
                    if meter:
                        meter.rotations += 1
                key = source[left:right]
                result = fn(key)
                out.append(result)
                if meter:
                    meter.installed += 1
                    meter.live_bytes += n
                insert(trial, tag, [batch, left, key, result])
                misses += 1
                if misses == MISS_LIMIT:
                    misses, skip = 0, BYPASS
        return out

    return run


# Each function is also run directly, without any cache-specific logic.
def line_count(paragraph):
    return len(wrap(paragraph.decode("ascii"), width=48))


def energy(samples):
    return sum(value * value for value, in iter_unpack("<h", samples))


def kit_mass(recipe):
    return sum(row["units"] * row["grams"] for row in loads(recipe))


def bundle(items, order=None):
    """Build input outside evaluation. Every requested slice is proper."""
    spans = []
    left = 1
    for item in items:
        spans.append((left, left + len(item)))
        left += len(item)
    if order is not None:
        spans = [spans[i] for i in order]
    return b"!" + b"".join(items), spans


def examples():
    draw = Random(1).random
    words = b"oak table arch linen room garden chair floor wall lamp desk".split()
    notes = [b" ".join(words[int(draw() * len(words))] for _ in range(80 + i))
             for i in range(30)]
    # Six shared paragraphs and one new note per document.
    yield "layout", line_count, [bundle(notes[:6] + [note]) for note in notes[6:]]

    draw = Random(2).random
    blocks = [pack("<512h", *(int(draw() * 65536) - 32768 for _ in range(512)))
              for _ in range(12)]
    # A test signal assembled by referring into one bank of waveform blocks.
    yield "signal", energy, [bundle(blocks, list(range(12)) * 20)]

    # A repeated stock kit twice, then eight custom kits per packing list.
    recipes = [dumps([dict(units=1 + j % 7, grams=10 + (i * 71 + j) % 997)
                      for j in range(16)]).encode("ascii") for i in range(264)]
    yield "packing", kit_mass, [bundle([recipes[i % 8]] * 2 + recipes[k:k + 8])
                                for i, k in enumerate(range(8, 264, 8))]

    distinct = [bytes([i]) * 512 for i in range(256)]
    yield "one-pass", energy, [bundle(distinct)]
    yield "cycle", energy, [bundle(distinct[:63], list(range(63)) * 4)]
    # Same tag, last byte different. Start by protecting one entry.
    near = [b"x" * 511 + bytes([i]) for i in range(4)]
    yield "collision", energy, [bundle(near, [0, 0] + [1, 2, 3] * 80)]
    yield "phase", energy, [bundle(distinct[:17], list(range(16)) + [16] * 64)]
    yield "gates", energy, [bundle([b"", b"xx", b"x" * 62, b"x" * 8194],
                                  list(range(4)) * 12)]
    yield "cheap", lambda b: b[0], [bundle([distinct[0]] * 64)]


class Count:
    def __init__(self, fn):
        self.fn = fn
        self.calls = self.size = 0

    def __call__(self, key):
        self.calls += 1
        self.size += len(key)
        return self.fn(key)


def compare(name, fn, batches):
    plain, eager, coordinate, lazy = (Count(fn) for _ in range(4))
    expected = [direct(plain, buf, spans) for buf, spans in batches]
    cached = lru_cache(maxsize=CAPACITY)(eager)
    outputs = [direct(cached, buf, spans) for buf, spans in batches]
    assert outputs == expected

    # A cheap competing transformation when positions repeat in one batch.
    for (buf, spans), answer in zip(batches, expected):
        @lru_cache(maxsize=CAPACITY)
        def at(left, right):
            return coordinate(buf[left:right])

        output = [at(*span) for span in spans]
        assert output == answer

    m = Meter()
    run = reuse(lazy, m)
    outputs = [run(buf, spans) for buf, spans in batches]
    assert outputs == expected
    hits = plain.calls - lazy.calls
    assert hits == m.probes - m.installed
    assert 0 <= hits - m.same_position <= m.checks
    assert m.reads == 2 * m.probes - (hits - m.promoted)
    assert m.oldest <= m.evicted <= m.installed
    assert m.installed - m.evicted <= CAPACITY
    assert m.live_bytes <= m.peak_bytes <= CAPACITY * MAX_KEY
    assert m.probes <= m.reads <= 2 * m.probes
    print(name, len(batches), *(f"{c.calls}/{c.size}" for c in
                                (plain, eager, coordinate, lazy)))
    print(" ", m)
    if m.rotations:
        fixed = Count(fn)
        control = Meter()
        run = reuse(fixed, control, rotate=False)
        outputs = [run(buf, spans) for buf, spans in batches]
        assert outputs == expected
        print("  fixed samples", f"{fixed.calls}/{fixed.size}", control)


if __name__ == "__main__":
    print("case batches direct(calls/bytes) slice-LRU span-LRU reuse")
    for case in examples():
        compare(*case)
