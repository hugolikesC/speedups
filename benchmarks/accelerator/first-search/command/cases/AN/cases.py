"""Concentrate the same byte pair at one offset in many different terms."""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Term length, pair offset, distinct variants, pair spacing, burst
    # document length and number of pieces in a separate split recording.
    shapes = (
        (12, 0, 58, 4, 8192, 1),
        (16, 7, 59, 16, 16384, 2),
        (20, 18, 122, 8, 32768, 4),
        (31, 1, 123, 32, 65536, 8),
        (64, 31, 634, 64, 24576, 16),
        (126, 62, 250, 7, 40960, 32),
        (255, 253, 121, 256, 16384, 64),
        (1024, 511, 60, 16, 65536, 128),
    )
    for width, offset, count, spacing, length, pieces in shapes:
        values = rng.sample((0, 10, 128, 255, rng.randrange(32, 127)), 5)
        a, b, left, right, border = (bytes([v]) for v in values)
        pair = left + right

        # The opening file contains the surrounding pairs but keeps the
        # marker bytes apart. Vary positions away from the marker itself.
        opening = (a + a + b + b + a + left + b + left + a + right + b + right) * 512
        free = [i for i in range(width) if not offset - 1 <= i <= offset + 2]
        positions = rng.sample(free, (count - 1).bit_length())
        variants = []
        for number in range(count):
            word = bytearray(a * width)
            word[offset:offset + 2] = pair
            for bit, position in enumerate(positions):
                if number & (1 << bit):
                    word[position] = b[0]
            variants.append(bytes(word))

        # Wide spacing lets the first variant recur. Tight spacing puts
        # another marker inside each candidate before the final full term.
        frame = pair + a * (spacing - 2)
        stream = a * (offset % spacing) + frame * (length // spacing + 1)
        burst = stream[:length - width] + variants[-1]
        block = 8192 // pieces
        fragments = tuple(stream[i:i + block] for i in range(0, 8192, block))
        mixed = b"".join(variants[:8192 // width])

        # A separate border byte marks a word split inside its marker.
        # Revisit earlier matches after changing the set of active terms.
        bridge = border * offset + pair + border * (width - offset - 2)
        cut = offset + 1
        files = (opening, variants[0], burst, b"", bridge[:cut], bridge[cut:],
                 mixed, *fragments, variants[-1], variants[0])
        words = variants + [bridge, left, right, border]
        words.insert(63, variants[0])
        words.insert(64, variants[0])
        yield files, tuple(words)
