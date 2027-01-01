"""Long literals among mostly short files, with one large document per set."""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Reserve two adjacent 255 bytes for a match split between files.
    noise = rng.randbytes(32771).replace(b"\xff", b"\x17")
    tile = noise[:1023] + b"\xff"
    alphabet = bytes(range(256))
    layouts = (
        (noise, 11, 0),
        (b"\x00\x00\x01\x01" * 16384, 63, 32),
        (alphabet * 97, 64, 64),
        (b"Z" * 30000 + b"!", 25, 6),
        ((b"a" * 1023 + b"b") * 37, 127, 63),
        ((tile * 47)[:-1], 31, 31),
        (b"\x00\xff" * 32767 + b"\x7f", 191, 128),
        (b"." * 8192 + noise[:1024] + b"." * 12289, 88, 4),
    )
    for mode, (body, small_count, position) in enumerate(layouts):
        head, tail = body[:1023], body[-1023:]
        split = b"\xff\xff" + body[:1022]
        # In the first set every short file is too small for every term.
        # The others include exact 1023-byte hits one byte below the limit.
        cut = 512 if mode == 0 else 1
        edges = (body[:1024 - cut], body[-(1024 - cut):])
        files = [split[:cut], split[cut:], b"", *edges]
        while len(files) < small_count - 2:
            size = rng.randrange(129)
            start = rng.randrange(len(body) - size + 1)
            files.append(body[start:start + size])
        files.extend(edges)
        files.insert(position, body)

        words = [split, head, tail, body[:1024], body[-1024:]]
        for i in range(20 + mode):
            width = 1024 - (mode + 1) * i
            last = len(body) - width
            start = (0, last, last // 2, rng.randint(0, last))[i % 4]
            hit = body[start:start + width]
            # The four-byte binary period contains every binary pair.
            # Flipping a bit can spoil a full match while keeping common pairs.
            cut = (0, width - 1, width // 2, rng.randrange(width))[i % 4]
            near = hit[:cut] + bytes([hit[cut] ^ 1]) + hit[cut + 1:]
            words.extend((hit, near))

        # Repeat both hits and misses. Some sets also mix in short suffixes.
        words.extend((split, head, words[5]))
        if mode % 2:
            words.extend((b"\x00", b"\xff", b"\xff\xff", tail[-7:], b"\xff"))
        if mode == 5:
            words.append(tile[-2:])
        if mode == 7:
            words.extend((noise[:1024], noise[1:1024]))
        yield tuple(files), tuple(words)
