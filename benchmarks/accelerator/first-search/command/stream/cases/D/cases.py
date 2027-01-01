"""Place two-byte literals at the first and last possible start positions.

A scan can skip the last partial stride, miss an exact fit, or carry a
byte between documents. Distinct end markers separate those errors from
losing duplicate bits or forgetting a match when a busy scan restarts.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    alphabet = [v for v in range(1, 255) if v not in (10, 13)]
    rng.shuffle(alphabet)
    tags = tuple(bytes([v]) for v in alphabet)
    a, b, pad = tags[:3]

    # Consecutive lengths move the last start through every alignment.
    starts = tuple(b"\x00" + t for t in tags[:64])
    ends = tuple(t + b"\xff" for t in tags[64:128])
    files = tuple(starts[i] + tags[-1] * (508 + i) + ends[i] for i in range(64))
    yield files, starts + ends + (b"\xff\x00", b"\x00\xff")

    # Exact fits, overlapping pairs and a missing byte of a longer word.
    left, right = a + b, b + a
    tiny = (b"", a, b, left, right, left + a, right + b)
    files = tiny + tuple(left + pad * (3072 + i) + right for i in range(9))
    words = (a, b, left, right, left + a, right + b, left + right)
    yield files, words + tuple(left + t for t in tags[2:52]) + tuple(
        t + right for t in tags[2:52])

    # Repeat each marker across adjacent bitmap words. Some pages use
    # the same marker at both ends and others contain neither marker.
    p, q = b"\x00\xff", b"\xff\x00"
    body = tags[2] * 6000
    files = (p + body + q, q + body + p, body, p + body + p, q + body + q)
    group = (p,) + tuple(t + p for t in tags[:62]) + (p, p)
    group += tuple(q + t for t in tags[:62]) + (q, q)
    yield files, group + group[::-1]

    # All possible pairs from two disjoint alphabets. The only second
    # letters are in the first and last pairs of each document.
    words = tuple(x + y for x in tags[:64] for y in tags[64:128])
    files = tuple(words[64*i] + tags[i] * (768 + i) + words[64*i + 63]
                  for i in range(64))
    yield files, words

    # The last byte of one file and first byte of the next look like
    # a third pair when the two files are read as one.
    centers = tags[2:62]
    files = tuple(b + t * (640 + i) + a for i, t in enumerate(centers))
    borders = tuple(w for t in centers for w in (b + t, t + a))
    seams = tuple(x + left + y for x, y in zip(centers, centers[1:]))
    yield files, (left, right) + borders + seams

    # Many nested matches between the markers, then switch their roles.
    run = pad * rng.randint(9000, 12000)
    files = (left + run + right, right + run + left, run, left, right)
    nested = tuple(pad * n for n in range(2, 305))
    long = (left + pad * 1022, pad * 1022 + right, pad * 1024)
    yield files, (left, right, a + a, pad, b) + nested + long + (right, left)
