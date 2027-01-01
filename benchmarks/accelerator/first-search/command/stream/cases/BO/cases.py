"""Shared binary stems with changing endings.

A candidate window can occur often even when its full term is absent.
The cases separate late mismatches, correlated suffix fields, nested hits
and file boundaries. The byte FF starts each record and never occurs in
its payload. A zero byte inside the stem is part of the literal.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    codes = [bytes([i]) for i in range(255) if i not in (10, 13)]
    rng.shuffle(codes)
    mark = b"\xff\x00" + b"".join(codes[:4])

    # Different starting alignments and a long run of near misses before hits.
    stem = mark + b"/assemblies/" + b"rail/" * 9
    terms = tuple(stem + c for c in codes[:192])
    decoys = b"".join(stem + c for c in codes[192:]) * 2
    hits = rng.sample(terms, 168)
    files = tuple(b"." * i + decoys + b"".join(hits[i::3]) for i in range(3))
    yield files, terms

    # Full-length literals differ only in byte 1024. Also ask for the stem
    # and a second copy of a literal that can finish exactly at EOF.
    stem = mark + b"x" * (1023 - len(mark))
    terms = tuple(stem + c for c in codes[:60])
    endings = rng.sample(terms, 6)
    files = tuple(b"." * i + (stem + codes[-1]) * 7 + term
                  for i, term in enumerate(endings))
    yield files, terms + (stem, endings[0])

    # Every three-byte window of every term occurs in each file. Only a
    # permutation of the two version fields actually occurs together.
    stem = mark + b"/factory/line/gear/revision/"
    terms = tuple(stem + a + b":lot:" + b for a in codes[:32] for b in codes[32:64])
    files = []
    for shift in rng.sample(range(32), 8):
        block = b"".join(terms[32 * i + (i + shift) % 32] for i in range(32))
        files.append(block * 3)
    yield tuple(files), terms

    # Adjacent suffix bytes fan out to 4096 terms. Each file exercises both
    # ends of a different bitmap word while leaving a gap in its middle.
    stem = mark + b"/bin/"
    terms = tuple(stem + a + b for a in codes[:64] for b in codes[64:128])
    files = []
    for k in range(0, len(terms), 64):
        gap = k + rng.randrange(1, 48)
        files.append(b" ".join(terms[k:gap] + terms[gap+16:k+64]))
    yield tuple(files), terms

    # Nested prefixes are hits before a terminator resolves the exact length.
    chain = tuple(mark + b"/draft/" + b"+" * i for i in range(1, 129))
    terms = tuple(s + tail for tail in (b"", b"!", b"?") for s in chain)
    depths = [0] + rng.sample(range(1, 128), 15)
    files = tuple((chain[i] + b"!" + chain[-1 - i] + b"?") * 16 for i in depths)
    yield files, terms + terms[63:65] + terms[127:130] + terms[255:258]

    # Each file cuts off the last record just before a byte that starts the
    # next file. Including single-byte queries also tests the short-key path.
    stem = mark + b"/process/" + b"t" * 70
    terms = tuple(stem + c for c in codes[:96])
    records = rng.sample(terms[:64], 32)
    files = tuple(codes[64 + i] + (stem + codes[-1]) * 10 + record + stem
                  for i, record in enumerate(records))
    yield files, terms + (b"\xff", b"\x00")
