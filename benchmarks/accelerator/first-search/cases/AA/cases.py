"""Literal searches with many words ending at the same byte."""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Distinct bytes keep each proper suffix from occurring earlier in the chain.
    source = bytes(rng.sample(range(1, 248), 177))
    yield (), (source, source[-1:], source)
    yield (b"", b"", b""), (source[-1:], source[-2:], source)

    # A single ending can match a whole chain, including duplicate words.
    for size in (3, 7, 8, 15, 16, 31, 32, 63, 64, 96, 127, 177):
        end = source[:size]
        words = [end[-k:] for k in range(1, size + 1)]
        words.extend((end, end[-1:], b"\xff" + end))
        rng.shuffle(words)
        files = (b"", end, end[size // 2:], end[:-1], b"\xff" + end,
                 b"\x00" + end + b"\n", end * 2)
        yield files, tuple(words)

    # Every possible leading byte shares a binary suffix. Repeat that suffix
    # on both sides of several output word boundaries in the second case.
    tail = b"\x00\xff\n" + source[:4]
    tags = [bytes([i]) + tail for i in range(256)]
    rng.shuffle(tags)
    files = tuple(b"".join(tags[i::64]) for i in range(64))
    yield files, tuple(tags)
    for index in (0, 31, 32, 63, 64, 127, 128, 191, 192, 255):
        tags[index] = tail
    yield (tail, b"") + files[2:], tuple(tags)

    # The longer word may still need another byte when its suffixes finish.
    for size in (2, 11, 29, 61):
        end = source[-size:]
        prefix = b"\xfe" + end
        words = (prefix + b"\x00", end + b"\xff", end, end[1:], end[-1:])
        yield (prefix, prefix + b"\xff", prefix + b"\x00", end[:-1]), words

    # Periodic suffixes recur at overlapping positions, even in a full file.
    for unit in (b"\x00", b"\xff\n", b"aba", b"\x80\x00\x80", source[:7]):
        run = (unit * 100)[-96:]
        words = tuple(run[-k:] for k in (96, 95, 65, 64, 63, 32, 17, 9, 3, 1))
        repeats = 8200 if len(unit) == 1 else 500
        yield (unit * repeats, run[1:], run * 2, run[:-1]), words + (run,)

    # Long near matches differ at the first byte. Splits in adjacent files
    # would create false matches if a search continued past the boundary.
    for size in (65, 128, 255, 512, 1023):
        end = bytes(rng.randrange(248) for _ in range(size))
        first = b"\xfc" + end
        second = b"\xfd" + end
        words = (first, second, end, b"\xfe" + end, end[1:], end[-64:],
                 end[-32:], end[-1:], second)
        cut = size // 2
        files = (first[:cut], first[cut:], end, b"\xfe", end, b"",
                 b"\xff" + end, first, second + b"\x00")
        yield files, words

    # Many long suffixes finish together just before, at or after 8 KiB.
    block = bytes(rng.randrange(1, 248) for _ in range(1024))
    starts = (0, 1, 2, 3, 4, 7, 8, 15, 16, 31, 32, 63, 64, 127)
    words = tuple(block[start:] for start in starts)
    for stop in (8191, 8192, 8193):
        data = b"\x00" * (stop - len(block)) + block + b"\xff" * (8200 - stop)
        yield (data,), words

    # Each additional byte unlocks another group of duplicate word positions.
    levels = (b"",) + tuple(source[-k:] for k in range(1, 64))
    yield levels, tuple(levels[1 + i % 63] for i in range(256))
