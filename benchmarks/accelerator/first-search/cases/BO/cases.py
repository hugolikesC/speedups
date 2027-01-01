"""Nested literal matches that finish on the same byte of a document."""

from random import Random


def cases(seed):
    rng = Random(seed)

    def chain(size, marker):
        # Only the last byte can complete any of these suffixes.
        alphabet = bytes(i for i in range(256) if i != marker)
        body = bytes(rng.choice(alphabet) for _ in range(size - 1))
        return body + bytes([marker])

    token = chain(12, 0)
    yield (), (token, token[-2:], token[-1:])
    yield (b"", token[:-1], b"", token[-1:], b""), (token, token[-2:], token[-1:])

    # Vary insertion order around matrix word boundaries. A shorter file
    # immediately after the complete token exercises per-document resets.
    markers = b"\x00\n\xff\x80\xc0"
    depths = (1, 2, 3, 5, 8, 15, 16, 31, 32, 63, 64, 65, 127, 128, 129)
    for index, depth in enumerate(depths):
        marker = markers[index % len(markers)]
        token = chain(depth, marker)
        words = [token[i:] for i in range(depth)]
        if index % 3 == 1:
            words.reverse()
        elif index % 3 == 2:
            rng.shuffle(words)
        pad = bytes([marker ^ 255]) * rng.randint(1, 11)
        files = (token, token[depth // 2:], token[:-1], token[-1:],
                 b"", pad + token, token + pad, token[:-1] + pad, token)
        yield files, tuple(words)

    # Distinct branches lead to a common suffix. The third branch is
    # merely a prefix of a longer word when its final byte is missing.
    for depth in (7, 17, 39, 61, 79):
        tail = chain(depth, 0)
        left, right, third = (prefix + tail for prefix in (b"\xff", b"\n", b"\x80"))
        words = [left, right, third + b"!", left, right, tail]
        words.extend(tail[i:] for i in range(depth))
        rng.shuffle(words)
        files = (tail + left, third, right + left, left + right, b"\0" + third,
                 tail[-3:] + right, third + b"!", b"", left, right)
        yield files, tuple(words)

    # Duplicate suffixes in separate output words. Each successive row
    # removes the longest remaining suffix but retains the common ending.
    for count in (191, 192, 193, 255, 256):
        token = chain(64, 255)
        files = tuple(token[i:] for i in range(64))
        words = tuple(token[i % 64:] for i in range(count))
        yield files, words

    # Put duplicate endpoints on opposite sides of each bit boundary.
    token = chain(16, 128)
    words = [token[rng.randrange(1, 16):] for _ in range(130)]
    words[63] = words[64] = token
    words[127] = words[128] = b"<" + token
    yield (token[1:], token, b"<" + token, b"", token[-1:] + token), tuple(words)

    # A single isolated endpoint at maximum length and many overlapping
    # endpoints in periodic data, with incomplete copies split over files.
    sizes = tuple(range(1, 33)) + (63, 64, 65, 127, 128, 129, 255, 256, 257,
                                   511, 512, 513, 1023, 1024)
    for unit in (chain(1024, 10), b"\0", b"\xff\n", b"\x80\0\xfe\r"):
        token = unit * (1024 // len(unit))
        words = [token[-size:] for size in sizes]
        words.extend((token, token[:-1] + bytes([token[-1] ^ 1])))
        rng.shuffle(words)
        stream = token.rjust(8200, b"\0") if unit == token else unit * (8200 // len(unit))
        yield (token[:513], token[513:], token, b"", token[:-1], stream), tuple(words)
