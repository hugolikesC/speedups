"""Literal searches with zero and all-one bytes at competing anchor positions."""

from random import Random


ZERO = b"\x00"
FULL = b"\xff"


def _pack(files, terms):
    # Repeat single bytes and longer terms at distant bit positions.
    head = (ZERO, FULL, b"\x80", ZERO + FULL, FULL + ZERO, b"\x80\x00")
    terms = tuple(terms)
    return tuple(files), head + terms + terms[:2] + head[:2]


def cases(seed):
    rng = Random(seed)
    polarities = ((ZERO, FULL), (FULL, ZERO))

    # An isolated opposite byte can occur at any offset, including either end.
    files = (ZERO * 9400, FULL * 9400, b"", ZERO * 64 + FULL + ZERO * 64,
             FULL * 64 + ZERO + FULL * 64)
    yield _pack(files, (a * k + b + a * (64 - k)
                        for a, b in polarities for k in range(65)))

    # Equal lengths make each transition point specific to one document.
    ramps = tuple(ZERO * k + FULL * (191 - k) for k in range(192))
    yield _pack(ramps, reversed(ramps))

    # These transitions appear only across document boundaries.
    files = (ZERO * 200, FULL * 200, b"") * 48
    yield _pack(files, (a * k + b * (64 - k)
                        for a, b in polarities for k in range(1, 64)))

    # Nested prefixes and suffixes, with both phases and exact length cutoffs.
    wave = (ZERO + FULL) * 512
    files = (wave * 64, b"", wave[:63], wave[::-1], wave[:126], wave[:127])
    yield _pack(files, (part for n in range(2, 128)
                        for part in (wave[:n], wave[-n:])))

    # A long exact word competes with copies that differ in a single byte.
    block = bytes(rng.choice((0, 255)) for _ in range(1024))
    files = (block * 20, block[:-1], block[1:], b"", block[::-1], block)
    terms = [block, block[::-1]]
    for k in (*range(0, 1024, 19), 1023):
        terms.append(block[:k] + bytes([255 - block[k]]) + block[k + 1:])
    yield _pack(files, terms)

    # Frequent near matches followed by a short file containing a real match.
    band = ZERO * 32 + FULL * 32
    short = band * 2 + ZERO * 12 + FULL
    files = (band * 400, short, b"", band * 5, short)
    yield _pack(files, (band * 2 + band[:k] + bytes([255 - band[k]])
                        for k in range(64)))

    # Move the rare reversed pair across every offset of a 65-byte term.
    files = (ZERO * 280 + FULL + ZERO + FULL * k for k in range(64))
    yield _pack(files, (ZERO * (63 - k) + FULL + ZERO + FULL * k
                        for k in range(64)))

    # Skew the early pair counts, then repeat a dense set of overlapping hits.
    bits = bytes(rng.choice((0, 255)) for _ in range(4096))
    files = (ZERO * 12000, FULL * 12000, bits, bits[::-1], b"", bits)
    yield _pack(files, (bits[k:k + 7 + k % 53] for k in range(630)))
