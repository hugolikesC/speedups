"""A quiet prefix gives way to dense pair matches in just one document."""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Vary the row that changes character and the width of the output.
    # Columns give term count, document count, row, row size and burst size.
    layouts = (
        (32, 2, 0, 24000, 5600),
        (63, 3, 1, 32767, 8192),
        (64, 5, 4, 32768, 4096),
        (65, 9, 2, 32769, 7200),
        (127, 16, 8, 49152, 9001),
        (193, 33, 31, 60000, 11000),
        (257, 64, 0, 65535, 12288),
        (640, 192, 127, 65536, 16000),
    )
    for variant, (width, count, hot, size, burst) in enumerate(layouts):
        symbols = bytes(rng.sample(range(1, 250), 40))
        a = b"\x00" + symbols[:variant % 3]
        b = symbols[4:5 + variant % 2]
        quiet = symbols[8:]

        # Every adjacent pair of each core term occurs in the repeating
        # burst, but the burst never has three consecutive copies of a.
        motif = a + a + b
        core = []
        for i in range(width - 7):
            left, right = i % 16, i // 16
            if variant in (0, 4):
                word = a * (i + 3)
            elif variant in (2, 5):
                word = (a + b) * (left + 1) + a * 3 + (b + a) * (right + 1)
            elif variant in (3, 6):
                bits = (a if i & (1 << k) else b for k in range(8))
                word = a * 3 + b"".join(a + bit for bit in bits) + a
            else:
                word = a * (left + 3) + b + a * (right + 3)
            core.append(word)

        # Mix duplicates and single bytes with a term spanning two rows.
        long_word = b"\x00" * 1024
        words = core + [b"\x00", b"\xff", b"\xfd\xfe", long_word,
                        core[0], core[-1], core[-1] + b"\xfd"]
        rng.shuffle(words)

        # Isolated hits outside the burst test restoration between files.
        files = [b"\xfe" + rng.choice(core)[:120] + b"\xfd" for _ in range(count)]
        files[(hot + 1) % count] = b"\xfe" + long_word + b"\xfd"
        if count > 4:
            files[(hot + 2) % count] = b""

        # Some terms resolve early. Others occur only after the burst.
        prefix = b"\xfe" + core[0] + b"\xfc"
        suffix = b"\xfc" + core[-1] + b"\xfd"
        gap = size - len(prefix) - len(suffix) - burst
        filler = (quiet * (gap // len(quiet) + 1))[:gap]
        dense = (motif * (burst // len(motif) + 1))[:burst]
        files[hot] = prefix + filler + dense + suffix
        yield tuple(files), tuple(words)
