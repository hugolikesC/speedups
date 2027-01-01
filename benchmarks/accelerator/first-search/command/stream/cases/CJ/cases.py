"""Repeated documents interleaved with rearrangements of the same pieces.

Retiring a match beyond its document can lose bits on a later identical copy.
Reusing a row for a permutation can add bits for neighbors that have changed.
One swap, full reversal, byte rotations and empty rows test both errors. The
last batch hides the ordering in run lengths so short windows look alike.
"""

from random import Random


def _rows(rng, pieces, cycles, rounds):
    forward = b"".join(pieces) * cycles
    reverse = b"".join(reversed(pieces)) * cycles
    mixed = b"".join(rng.sample(pieces, len(pieces))) * cycles
    # Separating even and odd positions can remove every queried join.
    separated = b"".join(pieces[::2] + pieces[1::2]) * cycles
    changed = pieces.copy()
    i = len(changed) // 2
    changed[i - 1], changed[i] = changed[i], changed[i - 1]
    swapped = b"".join(changed) * cycles
    shorter = b"".join(pieces[1:]) * cycles
    # A near-copy always interrupts two equal, separately stored rows.
    repeat = [forward, swapped, bytes(bytearray(forward))]
    block = [reverse, swapped, mixed, separated, shorter, b"", b"", reverse,
             forward[1:] + forward[:1], forward[2:] + forward[:2]]
    files = []
    for _ in range(rounds):
        rng.shuffle(block)
        at = rng.randrange(len(block) + 1)
        files.extend(block[:at] + repeat + block[at:])
    return tuple(files)


def _queries(rng, words, count):
    # Spread duplicate requests across different output words.
    copies = (count + len(words) - 1) // len(words)
    result = (words * copies)[:count]
    rng.shuffle(result)
    return tuple(result)


def cases(seed):
    rng = Random(seed)
    alphabet = [c for c in range(1, 254) if c not in (10, 13)]
    # Piece count, width, bytes on either side of a join, cycles, rounds,
    # query count. Cover single bytes, short windows and full 1024-byte joins.
    for n, width, side, cycles, rounds, count in (
        (136, 1, 1, 8, 4, 513),
        (45, 9, 3, 4, 2, 129),
        (97, 17, 5, 3, 1, 219),
        (48, 32, 6, 1, 3, 4096),
        (12, 512, 512, 1, 1, 61),
    ):
        rng.shuffle(alphabet)
        labels = [bytes([c]) for c in [0, 254] + alphabet[:n - 2]]
        rng.shuffle(labels)
        pieces = labels
        if width > 1:
            # Adjacent labels can only occur at a piece boundary.
            filler = alphabet[n - 2:]
            center = bytes(rng.choice(filler) for _ in range(width - 2))
            pieces = [label + center + label for label in labels]
        # The largest dictionary asks about every ordered pair of pieces.
        steps = range(n) if count >= n * n else (-1, 1)
        words = [part[-side:] + pieces[(i + step) % n][:side]
                 for i, part in enumerate(pieces) for step in steps]
        words.append(b"\xff" * (2 * side))
        if width == 1:
            words.extend(labels)
            words.append(b"\xff")
        yield _rows(rng, pieces, cycles, rounds), _queries(rng, words, count)

    marker = bytes([rng.choice(alphabet)])
    runs = [marker + bytes(size) for size in range(1, 54)]
    rng.shuffle(runs)
    words = [part + runs[(i + step) % len(runs)] + marker
             for i, part in enumerate(runs) for step in (-1, 0, 1, 2, 3, 4)]
    words.append(marker + b"\xff")
    yield _rows(rng, runs, 3, 1), _queries(rng, words, 512)
