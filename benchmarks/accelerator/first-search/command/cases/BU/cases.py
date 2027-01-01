"""Interleaved suffix families with common adjacent pairs and late mismatches."""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Longest literal, number of suffix lengths, file count and nominal size.
    shapes = (
        (10, 9, 192, 129), (23, 21, 65, 509),
        (37, 36, 64, 1031), (65, 64, 33, 1025),
        (97, 96, 9, 4096), (143, 80, 7, 8191),
        (257, 38, 4, 16384), (1024, 10, 2, 32769),
    )
    for width, depth, count, size in shapes:
        # Both cycles visit every directed pair between {a,b} and {c,d}.
        a, b = b"\0", b"\xff"
        c, d = (bytes([v]) for v in rng.sample(range(1, 255), 2))
        flip = {a: b, b: a, c: d, d: c}
        left = a + c + b + d + b + c + a + d
        right = a + d + b + c + b + d + a + c
        phase = rng.randrange(8)
        p = (left * (size // 8 + 2))[phase:phase + size]
        q = (right * (size // 8 + 2))[phase:phase + size]
        words = [a, b, c, d, a, left, right, (a + c) * 5]

        # Alternately grow two suffix chains. Siblings change the final
        # symbol, the initial symbol or the entire second half of a term.
        for n in range(width - depth + 1, width + 1):
            x, y = p[-n:], q[-n:]
            cut = n // 2
            bridge = x[:cut] + y[cut:]
            words.extend((x, y, flip[x[:1]] + x[1:], x[:-1] + flip[x[-1:]],
                          y[:-1] + flip[y[-1:]], bridge))
        rng.shuffle(words)
        words.extend((y, bridge))
        words[63:63] = [x, x]

        # The longest bridge straddles the first two files. If present,
        # the third file ends with that same bridge intact.
        edge = size - width + cut
        start = (phase + edge) % 8
        files = [p[:edge], (right * (size // 8 + 2))[start:start + size]]
        for i in range(2, count):
            if i % 9 == 2:
                data = p[:edge] + q[edge:]
            elif i % 9 == 3:
                data = q[:-width] + x[:-1] + flip[x[-1:]]
            elif i % 9 == 4:
                data = b""
            elif i % 9 == 5:
                data = files[0]
            elif i % 9 == 6:
                data = (a + c) * 4 + a
            else:
                block = 8 * rng.randint(1, width // 8)
                pair = p[:block] + q[:block]
                data = (pair * (size // len(pair) + 1))[:size]
            files.append(data)
        yield tuple(files), tuple(words)
