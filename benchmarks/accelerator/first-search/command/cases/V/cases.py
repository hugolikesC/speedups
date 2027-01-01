"""Literal searches with long runs and small differences near the last byte."""

from random import Random


def cases(seed):
    rng = Random(seed)
    a, b, c, d = (bytes([v]) for v in rng.sample(range(1, 256), 4))

    # The longest suffix fits exactly in just one file. Repeat its bit
    # on both sides of the first 64-term boundary.
    tails = tuple(a * k + b for k in range(962, 1024))
    yield (a * 65535 + c, a * 1022 + b, b"", tails[-1], a * 960 + b), (
        tails + (a * 1024, tails[-1], tails[-1], a * 64 + d, b, a))

    # Make both pairs around b common before the uniform files arrive.
    # A final a distinguishes a full match from a truncated match.
    run = a * 5600
    decoy = (a + b) * 2600
    files = (decoy,) * 8 + (run + b + a, decoy, run, decoy, run + b,
                            decoy, run + c, decoy, run + b + a)
    words = tuple(a * k + b + a for k in range(40, 264))
    yield files, words + (a * 10, b, b + a * 5 + c)

    # Each marker ends many nested terms. Vary just the final run length
    # to move the cutoff back and forth between documents.
    chunk = (a * 127 + b) * 40
    sizes = (0, 128, 129, 126, 255, 254, 1, 320)
    yield tuple(chunk + a * n + b for n in sizes), tuple(
        a * n + b for n in range(1, 322))

    # A tempting two-byte ending is usually in the next file.
    split = tuple(part for n in range(64)
                  for part in (a * (256 + n), b + c + a * (255 - n)))
    full = a * 256 + b + c
    words = tuple(a * k + b + c for k in range(180, 340))
    yield (full,) + split + (b"", full), words + (b + c, a * 256)

    # All 256 suffix bytes after NUL padding. The duplicate and the
    # one-byte term bring the combined term length to 65536 bytes.
    zero = b"\x00"
    endings = rng.sample(range(256), 120)
    files = tuple(zero * (253 + i % 3) + bytes([v]) for i, v in enumerate(endings))
    words = tuple(zero * 254 + bytes([v]) for v in range(256))
    yield (zero * 8192,) + files, words + (words[0], zero)

    # Maximum file and term counts, with duplicate terms in reverse order.
    half = tuple(a * k + tail for k in range(60, 140) for tail in (a, b, c, d))
    files = tuple(a * (90 + i % 48) + (b, c, a)[i % 3] for i in range(192))
    yield files, half + half[::-1]

    # Move one differing byte through a fixed-width term. One extra
    # trailing byte in a document enables one more alignment.
    run = a * 6000
    files = tuple(run + b + a * n for n in (127, 0, 126, 1, 128, 0))
    yield files, tuple(a * k + b + a * (255 - k) for k in range(1, 256))

    # Every adjacent pair occurs in the repeated chunk, yet the double
    # marker follows a single a. Add a full ending only in selected files.
    chunk = a * 255 + b + a + b + b
    end = a * 255 + b + b
    words = tuple(a * k + b + b for k in range(120, 321))
    yield (chunk * 75, chunk * 70 + end, end, chunk * 6, b + b), (
        (a, b, a * 255) + words + (end, b + b))
