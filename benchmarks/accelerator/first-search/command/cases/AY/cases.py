"""A long repeating document followed by isolated matches in unrelated bytes."""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Vary the period and the number of bits needed for terms and documents.
    for width, size, terms, count in (
        (3, 12288, 32, 2),
        (4, 16385, 63, 3),
        (5, 24575, 64, 31),
        (6, 32768, 65, 32),
        (7, 40961, 127, 63),
        (8, 65536, 128, 64),
        (11, 49151, 257, 65),
        (13, 57344, 640, 192),
    ):
        marker = bytes([rng.randrange(1, 192)])
        unit = b"\0" * (width - 1) + marker
        dense = (unit * (size // width + 1))[-size:]

        # A zero changes the marker spacing but leaves every adjacent pair
        # common. In alternate cases an inserted byte gives a rare pair.
        extra = b"\0" if width % 2 else b"\xfe"
        regular, shifted = [], []
        for i in range((terms - 10) // 2):
            start = (i // 64) % width
            length = 2 * width + i % 64
            word = dense[start:start + length]
            cut = length // 2
            regular.append(word)
            shifted.append(word[:cut] + extra + word[cut:])

        # Only the file boundary puts a marker just before byte 255.
        # Place isolated words near the start, across 4096 and at the end.
        sparse = bytearray(rng.randrange(192, 252) for _ in range(8192 + width))
        sparse[0] = 255
        for pos, word in ((1, regular[0]), (4095, shifted[1]),
                          (len(sparse) - len(shifted[3]), shifted[3])):
            sparse[pos:pos + len(word)] = word
        files = [dense, bytes(sparse)]

        # A later short document may contain only a previously removed word.
        for j in range(count - 2):
            k = j % len(regular)
            files.append((regular[k], b"", shifted[k], marker)[j % 4])

        # Include long partial matches and duplicates of both kinds of word.
        words = regular + shifted + [
            b"\0", marker, b"\xff", b"\xfd", marker + b"\xff",
            dense[:1024], dense[:511] + extra + dense[511:1023],
            regular[0], shifted[1], b"\0",
        ]
        if terms % 2:
            words.append(b"\xff")
        rng.shuffle(words)
        yield tuple(files), tuple(words)
