"""Demand-driven validation of aligned, fixed-width byte edits."""

from itertools import compress
from random import Random


def label():
    return ("Repair grayscale scan lines using a reference exposure",
            "Proofread ASCII paragraphs while preserving case and punctuation",
            "Revise order quantities subject to stock and pack sizes",
            "Process short order forms with nearly every quantity revised")


def _scan(old, new, ref, i):
    x = ref[i]
    return abs(new[i] - x) < abs(old[i] - x)


def _proof(old, new, unused, i):
    a, b = old[i], new[i]
    return (65 <= a <= 90 and 65 <= b <= 90 or
            97 <= a <= 122 and 97 <= b <= 122)


def _order(old, new, limits, i):
    stock, pack = limits
    x = new[i]
    return x <= stock[i] and x % pack[i] == 0


def _validator(tag):
    if tag == "scan":
        return _scan
    if tag == "proof":
        return _proof
    return _order


def _row(old, new, gate, info, accept):
    result = bytearray(old)
    for i in range(len(old)):
        if old[i] != new[i] and gate[i] and accept(old, new, info, i):
            result[i] = new[i]
    return bytes(result)


def direct(payload):
    tag, rows = payload
    accept = _validator(tag)
    return tuple(old if old == new else _row(old, new, gate, info, accept)
                 for old, new, gate, info in rows)


def strong(payload):
    """Skip equal blocks in native byte comparisons and filter locked offsets."""
    tag, rows = payload
    accept = _validator(tag)
    answers = []
    for old, new, gate, info in rows:
        if old == new:
            answers.append(old)
            continue
        n = len(old)
        if n <= 32:
            answers.append(_row(old, new, gate, info, accept))
            continue
        result = bytearray(old)
        for start in range(0, n, 32):
            stop = start + 32
            if old[start:stop] == new[start:stop]:
                continue
            # The gate slice ends the iterator at the end of a short last block.
            for i in compress(range(start, stop), gate[start:stop]):
                if old[i] != new[i] and accept(old, new, info, i):
                    result[i] = new[i]
        answers.append(bytes(result))
    return tuple(answers)


_NONZERO = b"\x00" + b"\x01" * 255


def _sparse(raw):
    flags = raw.translate(_NONZERO)
    i = flags.find(1)
    while i >= 0:
        yield i
        i = flags.find(1, i + 1)


def optimized(payload):
    """Push the gate into the byte differences before enumerating edits."""
    tag, rows = payload
    accept = _validator(tag)
    unpack = int.from_bytes
    answers = []
    for old, new, gate, info in rows:
        if old == new:
            answers.append(old)
            continue
        n = len(old)
        if n <= 32:
            answers.append(_row(old, new, gate, info, accept))
            continue
        delta = unpack(old, "little") ^ unpack(new, "little")
        # Each gate byte is zero or one. Multiplying by 255 cannot carry.
        live = delta & (unpack(gate, "little") * 255)
        if not live:
            answers.append(old)
            continue
        raw = live.to_bytes(n, "little")
        indices = compress(range(n), raw) if live.bit_count() > n // 2 else _sparse(raw)
        result = bytearray(old)
        for i in indices:
            if accept(old, new, info, i):
                result[i] = new[i]
        answers.append(bytes(result))
    return tuple(answers)


def cases(seed):
    draw = Random(seed).random

    def pick(stop):
        return int(draw() * stop)

    def gate(n):
        return bytes(pick(5) < 3 for _ in range(n))

    def scan():
        n = 64 * (12 + pick(5))
        old = bytes(20 + pick(216) for _ in range(n))
        ref = bytes(x + pick(21) - 10 for x in old)
        new = bytes(x + pick(23) - 11 if pick(60) == 0 else x for x in old)
        return old, new, gate(n), ref

    def proof():
        words = (b"After", b"rain", b"the", b"River", b"winds", b"slowly,",
                 b"around", b"stone", b"bridges.", b"Over", b"water", b"birds",
                 b"glide", b"quietly", b"past", b"reeds", b"at", b"dawn.")
        old = b" ".join(words[pick(len(words))] for _ in range(115 + pick(42)))
        alphabet = b"abcdefghijklmnopqrstuvwxyz ABCDEFG.,"
        new = bytes(alphabet[pick(len(alphabet))] if pick(75) == 0 else x
                    for x in old)
        return old, new, gate(len(old)), None

    def orders(n, rate):
        pack = bytes(1 + pick(4) for _ in range(n))
        stock = bytes(80 + pick(176) for _ in range(n))
        old = bytes(k * pick(20) for k in pack)
        new = bytes(pick(160) if pick(100) < rate else x for x in old)
        return old, new, gate(n), (stock, pack)

    return {
        "first": ("scan", tuple(scan() for _ in range(8))),
        "second": ("proof", tuple(proof() for _ in range(9))),
        "third": ("order", tuple(orders(760 + pick(241), 2) for _ in range(8))),
        "adverse": ("order", tuple(orders(12 + pick(45), 92) for _ in range(128))),
    }
