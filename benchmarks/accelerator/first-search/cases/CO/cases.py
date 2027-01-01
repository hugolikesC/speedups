"""Literal searches at neighboring byte strides and pattern lengths."""

from random import Random


def cases(seed):
    rng = Random(seed)

    # Keep each batch at one width. On either side of a power of two,
    # successive matching windows can overlap or leave a gap.
    for base in (4, 8, 16, 32, 64, 128, 256, 512, 1024):
        for delta in (-1, 0, 1):
            stride = base + delta
            width = min(1024, base - delta)
            block = b"\xff\0" + bytes(rng.randrange(128) for _ in range(stride - 2))
            data = (block * 5)[:3 * stride + width]
            regular = data[:width]
            cut = width // 2
            broken = regular[:cut] + b"\x80" + regular[cut + 1:]
            late = regular[:-1] + b"\xfe"
            # Split the final key across two files, then end a file with it.
            files = (data, late[:cut], late[cut:], data[:-1] + b"\xfe")
            yield files, (regular, late, data[1:width + 1], broken, late)

    # Dense one- and two-byte repeats with many short prefixes. Vary
    # the final byte, and duplicate the first key at the highest bit.
    widths = (1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 23, 24, 25,
              31, 32, 33, 47, 48, 49, 63, 64, 65)
    for count in (63, 64, 65, 127, 128, 129, 255, 256):
        mark = bytes([rng.randrange(128, 255)])
        run = ((b"\0\n" if count % 2 else b"\0") * 512)[:512]
        files = tuple(run[:i] + (mark if i % 3 == 1 else b"") for i in range(63))
        words = []
        for i in range(count - 1):
            n = widths[i % len(widths)]
            ending = (run[n - 1:n], mark, b"\xff")[i % 3]
            words.append(run[:n - 1] + ending)
        words.append(words[0])
        yield files + (run,), tuple(words)

    # Two similar markers about 4096 bytes apart. The second ends
    # at the last byte, even in the largest 8200-byte file.
    for stride in (4095, 4096, 4097):
        marker = b"\xff\0\n" + rng.randbytes(2)
        first = marker + b"\0"
        last = marker + bytes([rng.randrange(1, 255)])
        data = b"\0" * stride + first + b"\0" * (stride - len(first)) + last
        words = tuple(data[-n:] for n in widths + (95, 96, 97, 127, 128, 129))
        words += (data[-129:-1] + b"\0", data[-129:-1] + b"\xff")
        yield (data[-129:-1], data[-1:], data), words

    # A common 1023-byte prefix at 0, 2047, 4095 and 6144. Only the
    # last byte distinguishes each full-length key.
    head = b"\xff" + bytes(rng.randrange(128) for _ in range(1022))
    parts = [(head + bytes([tag])).ljust(step, b"\0")
             for tag, step in enumerate((2047, 2048, 2049), 128)]
    data = b"".join(parts) + head + b"\x83"
    yield (data,), (head[1:], head, head + b"\x83", head + b"\x84")

    # Mixed lengths straddling 32, with no file to search.
    yield (), (head[:31], head[:32], head[:33])
