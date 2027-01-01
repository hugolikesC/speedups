"""Long uniform runs with brief interruptions in otherwise familiar text."""

from random import Random


def cases(seed):
    rng = Random(seed)

    # Many identical and nested hits. A few misses share their long ends.
    # Vary the number of requested bits on either side of a word boundary.
    for count in (1, 2, 7, 15, 31, 63, 64, 65, 127, 128, 129, 255, 256):
        fill = rng.choice((b" ", b".", b"0", b"\x00", b"\xff"))
        mark = bytes([rng.randrange(128, 240)])
        run = fill * rng.randrange(384, 512)
        cut = rng.randrange(24, len(run) - 24)
        page = run[:cut] + mark + run[cut:]
        words = []
        for i in range(count):
            stem = fill * rng.randint(1, 15)
            if i % 7 == 3:
                stem += mark + fill
            elif i % 7 == 5:
                stem += mark * 2
            words.append(stem)
        words[-1] = words[0]
        yield (run, page, b"", fill * 8, mark + run, run), tuple(words)

    # Moving a tiny gap by one byte changes the maximum uninterrupted run.
    # The fragments before and after a file boundary must stay separate.
    for width in (2, 8, 31, 32, 63, 64, 127, 255, 511):
        fill = bytes([rng.randrange(65, 91)])
        gap = rng.choice((b"\x00", b"\r\n", b"\xc0\x80", b"\xff"))
        run = fill * width
        pair = run + gap + run
        files = (run[:-1], fill, pair, pair[1:] + fill, pair[1:-1], gap + run, run + gap)
        words = (run, run + fill, run[:-1], pair, pair[1:], pair[:-1],
                 gap + run, run + gap, gap * 2, run[:-1] + gap + run[:-1])
        yield files, words + tuple(fill * i for i in range(1, 18))

    # A two-byte exception straddles a scan boundary or touches an endpoint.
    # Two small files then split the same exception across their boundary.
    for start in (0, 63, 1023, 4095, 8198):
        fill = bytes([rng.randrange(32, 127)])
        mark = b"\x00\xfe"
        page = fill * start + mark + fill * (8198 - start)
        words = [fill * size for size in range(1, 48)]
        for side in (0, 1, 15, 64, 131):
            words.extend((mark + fill * side, fill * side + mark))
        words.extend((fill * 1024, fill * 27 + mark[::-1], mark, mark * 2))
        rng.shuffle(words)
        yield (page, page[start:start + 1], page[start + 1:start + 2]), tuple(words)

    # Across 64 nearly identical pages, only queries touching the marker
    # can change. Common shorter terms recur in all four groups of bits.
    mark = bytes([rng.randrange(128, 256)])
    files = tuple(b" " * i + mark + b" " * (63 - i) for i in range(64))
    words = []
    for i in range(32):
        words.extend((b" " * i + mark, mark + b" " * i))
        words.extend(b" " * size for size in (1, 2, 3, 8, 15, 31))
    yield files, tuple(words)

    # Very long queries differ in just one position. Repeat the intact
    # query at distant bit positions and isolate a mark across two files.
    fill = bytes([rng.randrange(1, 128)])
    run = fill * 1024
    words = [run[:i] + b"\xff" + run[i + 1:] for i in (0, 1, 511, 512, 1022, 1023)]
    words.extend([run] + [fill * (1 + i % 12) for i in range(122)] + [run])
    yield (run[:-1], fill, run, words[2], words[3], run * 3), tuple(words)
    yield (b"", run[:512] + b"\xff", run[513:], run[1:]), tuple(reversed(words))
    yield (), tuple(words[:3])
