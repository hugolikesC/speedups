"""Literal searches with different bytes behind the same 5/6/5-bit key.

A key can suggest a candidate but cannot establish equality. Retiring one
match must also leave its neighbors available. Isolated impostors test full
comparisons, while dense collisions can trigger a switch mid-document.
"""

from random import Random


def _variants(rng, base):
    # Vary the top two bits of each byte. Every overlapping window
    # keeps its projected key, regardless of the alignment chosen.
    words = [
        bytes(b | (((n >> (2 * j)) & 3) << 6) for j, b in enumerate(base))
        for n in range(4 ** len(base))
    ]
    rng.shuffle(words)
    return tuple(words)


def cases(seed):
    rng = Random(seed)
    low = bytes(rng.sample([b for b in range(1, 31) if b not in (10, 13)], 8))
    sep = b"\xff"

    # Exhaust all eight discarded bits of one triple. Put genuine hits
    # before and after a long run of other members of the same bucket.
    a, b, c = low[:3]
    triples = [
        bytes((a + 32 * x, b + 32 + 64 * y, c + 32 * z))
        for x in range(8) for y in range(4) for z in range(8)
    ]
    rng.shuffle(triples)
    noise = (sep.join(triples[128:]) + sep) * 10
    files = tuple(
        triples[i] + sep * (i + 1) + noise + triples[126 - i] for i in range(6)
    )
    yield files, tuple(triples[:127])

    # One wrong bit at each possible position, well away from other
    # probes. Leave zero, one or two trailing bytes after a true hit.
    five = _variants(rng, low[:5])
    pad = bytes(rng.choices(range(224, 256), k=4400))
    files = []
    for i, j in enumerate((0, 63, 64, 127, 128, 190)):
        near = bytearray(five[100 + i])
        near[i % 5] ^= 128
        files.append(pad[:4300 + i] + near + pad[:300] + five[j] + sep * (i % 3))
    yield tuple(files), five[:191]

    # Move the triple within the literal. The 0x20 bit of an outer
    # byte matters when that byte becomes the center of a new window.
    frame = low[6:]
    framed = tuple(frame[:k] + w + frame[k:] for w in triples for k in range(3))
    pool = framed[:96] + framed[192:]
    files = tuple(pad[:i] + (sep.join(pool[i::8]) + sep) * 8 for i in range(8))
    yield files, framed[:192]

    # Split a maximum-length term across files. Other terms share all
    # but the final five bytes, even in the blocks that should miss.
    head = (low * 128)[:1019]
    long = tuple(head + w for w in five[:60])
    split = (long[0][:-1], b"", long[0][-1:])
    files = tuple(
        sep * i + (head + five[-1 - i] + sep) * 3 + long[1 + i] for i in range(6)
    )
    yield split + files, long

    # Repeated suffixes include one- and two-byte terms in distant slots.
    suffixes = tuple(w[k:] for w in five[:80] for k in range(5))
    files = tuple((sep.join(five[i:i + 128]) + sep) * 8 for i in (40, 240, 440, 640))
    yield files + (b"", five[0][-1:]), suffixes + suffixes[::-1]

    # Every window, even across record boundaries, projects to zero.
    words = _variants(rng, bytes(6))
    yield tuple(b"".join(words[i:i + 48]) * 16 for i in range(0, 384, 48)), words
