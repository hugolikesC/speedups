"""Exact shortcuts and deterministic, disjoint batches for three small tasks."""
import re
from itertools import islice
from operator import le
from random import Random

from gate import DEFER


_DATE = re.compile(r"\b[0-9]{4}-[0-9]{2}-[0-9]{2}\b")
_BANDS = tuple(bytes(range(i, i + 32)) for i in range(0, 256, 32))
_TABLES = tuple(bytes(base + (x & 31) for x in range(256)) for base in range(0, 256, 32))


def dates(text):
    return tuple(_DATE.findall(text))


def no_hyphen(text):
    return DEFER if "-" in text else ()


def ordered(ticks):
    return tuple(sorted(ticks))


def already_ordered(ticks):
    return ticks if all(map(le, ticks, islice(ticks, 1, None))) else DEFER


def jump(frame):
    """Do consecutive unsigned bytes ever differ by 32 or more?"""
    it = iter(frame)
    prev = next(it, 0)
    for v in it:
        if v > prev + 31 or prev > v + 31:
            return True
        prev = v
    return False


def one_band(frame):
    # Removing every byte from the first sample's aligned 32-value band
    # leaves nothing only when all adjacent differences are at most 31.
    if not frame or not frame.translate(None, _BANDS[frame[0] >> 5]):
        return False
    return DEFER


# Direct, guard, initial direct ns/item guesses, deliberately poor guesses.
TASKS = {
    "notices": (dates, no_hyphen, {0: 1500}, {0: 20}),
    "ticks": (ordered, already_ordered, {0: 700}, {0: 12000}),
    "frames": (jump, one_band, {0: 9000, 1: 200, 2: 200}, {0: 100, 1: 9000, 2: 9000}),
}

SIZE = 32
STEPS = 96
TEXT = ("The morning delivery has reached the receiving desk. "
        "Please put the crates on the shelves by the side entrance.")


def stream(task, seed, serial):
    """Yield (context, rows, expected) tuples. Serial numbers distinguish inputs."""
    rng = Random(seed)
    for step in range(STEPS):
        first, second = rng.sample(range(SIZE), 2)
        for context in range(3 if task == "frames" else 1):
            rows, expected = [], []
            for j in range(SIZE):
                serial += 1
                if task == "notices":
                    tag = f"2031-05-{step % 28 + 1:02d}"
                    suffix = " " + tag if j == first else " Walk-in." if j == second else ""
                    rows.append(f"Note {serial:08d}. {TEXT}{suffix}")
                    expected.append((tag,) if j == first else ())
                elif task == "ticks":
                    start = serial * 100
                    seq = tuple(range(start, start + 96))
                    expected.append(seq)
                    rows.append(seq[:-2] + seq[-2:][::-1] if j in (first, second) else seq)
                else:
                    # One device is quiet. The quiet role moves halfway through.
                    active = context != int(step >= STEPS // 2)
                    band = rng.randrange(8)
                    base = 32 * band
                    payload = bytearray(rng.randbytes(507).translate(_TABLES[band]))
                    if active:
                        payload[1 + rng.randrange(7)] ^= 128
                    elif j == first:
                        # Cross a band edge without crossing the jump threshold.
                        edge, other = (base, base - 1) if band else (31, 32)
                        payload[248:251] = bytes((edge, other, edge))
                    payload.extend(base + ((serial >> k) & 31) for k in range(0, 25, 5))
                    rows.append(bytes(payload))
                    expected.append(active)
            yield context, rows, expected
