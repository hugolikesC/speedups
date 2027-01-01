"""Three-byte literals can begin between probes or end at the very last byte.

Shifting blocks by zero through five bytes covers every alignment for both
two- and three-byte steps. Split files, overlapping triples and frequent
partial matches test whether a reported hit includes all three bytes in one
document. Repeated queries must survive changes of document and matcher.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    alphabet = [v for v in range(1, 255) if v not in (10, 13)]
    rng.shuffle(alphabet)
    tags = [bytes((0, v, 255)) for v in alphabet]
    pad = bytes(alphabet[-1:])

    # A 60-byte pitch preserves the phase. The final tag has no padding.
    blocks = [bytes(alphabet[130:187]).join(tags[i:96:2]) for i in range(2)]
    files = tuple(pad * phase + block for phase in range(6) for block in blocks)
    yield files, tuple(tags[:100])

    # A cut after either byte leaves a tempting match across the file seam.
    split = []
    for i in range(24):
        cut = 1 + (i // 6) % 2
        split.append(pad * (540 + i % 6) + tags[24 + i] + tags[i][:cut])
        split.append(tags[i][cut:] + pad * 540)
    yield tuple(split), tuple(tags[:48])

    # Every symbol shares its low five bits. Distinguish full bytes even
    # when many overlapping windows have identical projected keys.
    low = rng.choice([v for v in range(32) if v not in (10, 13)])
    symbols = [low + 32 * j for j in range(8)]
    triples = tuple(bytes((a, b, c)) for a in symbols for b in symbols for c in symbols)
    rings = [bytes(rng.sample(symbols, 8) + rng.sample(symbols, 4)) for _ in range(2)]
    yield tuple(b"\n" * k + ring * 180 for ring in rings for k in range(6)), triples

    # Scatter duplicate result bits across words. Alternate tiny fragments
    # with a complete tag at the end of a much larger file.
    queries = tags[:64] * 63 + [b"\x00", b"\xff", tags[2][:2], tags[3][1:]] * 16
    rng.shuffle(queries)
    fragments = []
    for k, tag in enumerate(tags[:6]):
        fragments.extend((tag[:1], tag[1:], b"", tag, pad * (4800 + k) + tag))
    yield tuple(fragments), tuple(queries)

    # Move a distinctive triple through long, nearly identical literals.
    offsets = (0, 1, 2, 509, 510, 511, 512, 513, 514, 1019, 1020, 1021)
    long_words = [pad * j + tags[i] + pad * (1021 - j) for i, j in enumerate(offsets)]
    # Shifting one padding byte to the end would require a byte past EOF.
    near = [word[1:] + pad for word in long_words[1:]]
    pages = tuple(pad * (2046 + max(0, 5 - i)) + word
                  for i, word in enumerate(long_words))
    yield pages, tuple(tags[:48] + long_words + near)

    # Both adjacent pairs of every query occur throughout this block,
    # separated by two filler bytes. Insert a real triple only at an edge.
    left, right = alphabet[:12], alphabet[12:24]
    terms = tuple(bytes((a, 0, b)) for a in left for b in right)
    noise = b"".join(t[:2] + pad * 2 + t[1:] for t in terms) * 3
    docs = []
    for k in range(6):
        docs.extend((pad * k + terms[k] + noise, noise + pad * k + terms[-1 - k]))
    yield tuple(docs), terms
