"""Check for missed final windows and false hits on partial literals.

Starts zero through five cover every alignment for steps of two and three.
Each group first shows only damaged copies, then repairs one edge at a
time. Repeated keys in the middle can cause a change of search method.
The last few files would form complete matches if joined across a boundary.
"""

from random import Random


def _flip(word, index):
    return word[:index] + bytes([word[index] ^ 128]) + word[index + 1:]


def _edges(keys, inset, tails=3):
    files = []
    for phase in range(6):
        for tail in range(tails):
            word = keys[(phase * tails + tail) * len(keys) // (6 * tails)]
            first = _flip(word, inset)
            last = _flip(word, len(word) - 1 - inset)
            # Keep both starts in the same residue class. Vary how many
            # bytes remain after the last possible complete match.
            distance = max(660, 6 * ((len(word) + 7) // 6))
            gap = distance - len(word)
            noise = b"\n" + first + b"\r" + last
            middle = (noise * (gap // len(noise) + 1))[:gap - 1] + b"\n"
            for left, right in ((first, last), (word, last), (first, word)):
                files.append(b"\n" * phase + left + middle + right + b"\r" * tail)

    for cut in range(1, min(4, len(keys[0]))):
        word = keys[-cut]
        files.extend((word[:-cut], word[-cut:] + b"\n" + word[:cut], word[cut:]))
    return tuple(files)


def cases(seed):
    rng = Random(seed)
    symbols = bytes(rng.sample([b for b in range(256) if b not in (10, 13)], 254))
    a, b, c = (bytes([v]) for v in symbols[:3])

    pairs = tuple(a + bytes([v]) for v in symbols[3:99])
    yield _edges(pairs, 0), pairs

    short = tuple(b + bytes([v]) + a + c for v in symbols[3:163])
    yield _edges(short, 1), short + short[::8]

    numbers = rng.sample(range(1000, 10000), 384)
    labels = tuple(b"SKU-" + str(n).encode("ascii") for n in numbers)
    yield _edges(labels[:128], 2), labels[:128]

    # Maximum-length terms with only a short gap between copies.
    wide = tuple(a * 510 + key + c * 510 for key in short[:48])
    yield _edges(wide, 0, tails=1), wide

    # One moving marker in a long run gives many nearly identical windows.
    runs = tuple(a * i + b + a * (192 - i) for i in rng.sample(range(1, 192), 180))
    yield _edges(runs, 1), runs + runs[:100][::-1]

    # Mix exact one-byte hits and duplicate labels on opposite sides of the list.
    tags = tuple(a + key + c + b for key in labels)
    singles = tuple(bytes([v]) for v in symbols)
    yield _edges(tags, 0), tags + singles + tags[::-1]
