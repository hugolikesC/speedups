"""Duplicate literal searches near page edges and bitmap boundaries.

A matcher can lose a start when it skips across a boundary or forget to
report every copy of a retired term. Place contrasting requests on either
side of word boundaries, including the last two slots of a full batch.
Truncated copies and phase shifts distinguish a complete hit from a fragment.
"""

from random import Random


def _spread(rng, pool, count):
    queries = [pool[i % len(pool)] for i in range(count)]
    rng.shuffle(queries)
    queries[:4] = pool[:4]
    for split in (32, 64, 128, 256, 512, 1024, 2048, count - 1):
        if split < count:
            queries[split - 1:split + 1] = pool[:2]
    return tuple(queries)


def cases(seed):
    rng = Random(seed)
    label = b"\0" + bytes(rng.sample(range(32, 127), 5))
    digits = rng.sample(range(128, 256), 128)
    tags = tuple(label + bytes((digits[i // 128], digits[i % 128]))
                 for i in range(768))
    first, second = tags[:2]
    pad = b"\x7f"

    # Complete records at the very end, in all three stride phases.
    files = []
    for position in (4094, 4095, 4096, 4097, 8191, 8192):
        front = b"".join(rng.sample(tags[2:98], 24))
        files.append(front + pad * (position - len(front)) + first)
    yield tuple(files), _spread(rng, tags[:98], 196)

    # The two rotations can start one byte apart in the same file.
    wave = bytes(digits[:2]) * 512
    pool = (wave[:11], wave[1:12], wave[:10] + pad)
    pool += tuple(wave[:size] for size in range(12, 108))
    files = tuple(pad * pos + wave[phase:phase + size]
                  for pos in (4095, 4096)
                  for phase, size in ((0, 11), (1, 11), (0, 512)))
    yield files, _spread(rng, pool, 204)

    # A one-byte query and a full tag start at packed offsets 4095 and 4096.
    queries = list(_spread(rng, tags, 4096))
    queries[511:514] = first[:-1], first[:1], first
    queries[2046:2049] = queries[511:514]
    files = []
    for pos in (4095, 4096, 4097, 4999, 5000, 5001):
        front = b"".join(rng.sample(tags[2:], pos // 8))
        tail = first[:-1] if pos % 3 == 2 else first
        files.append(front + pad * (pos % 8) + tail)
    yield tuple(files), tuple(queries)

    # Reverse the duplicate pair. A split tag must not join across files.
    files = [tags[i + 2] if i % 5 else b"" for i in range(64)]
    files[30] = pad * 4095 + first[:3]
    files[31] = first[3:] + pad * 4096
    for i in (0, 1, 32, 33, 62, 63):
        tail = first if i in (1, 32, 63) else first[:-1]
        files[i] = pad * (4096 - i % 2) + tail
    pool = (second, first) + tags[2:400] + (pad, first[:1])
    yield tuple(files), _spread(rng, pool, 4096)

    # Maximum-length words differ only in their last byte.
    long = tuple(tags[2] * 127 + tag for tag in tags[:40])
    files = (pad * 4095 + long[0], pad * 4096 + long[0][:-1],
             pad * 8191 + long[3], pad * 8192 + long[0] * 2)
    yield files, _spread(rng, long, 61)

    # After many near matches, the first whole copies straddle a 16-bit wrap.
    near = first[:-1] + pad
    body = near * 8191 + first[:-1] + first * 2
    rotated = first[1:] + first[:1]
    pool = (first, second, rotated, near, pad, first[:1]) + tags[2:124]
    yield (body, pad * 4096 + first[:-1], first[-1:]), _spread(rng, pool, 1024)
