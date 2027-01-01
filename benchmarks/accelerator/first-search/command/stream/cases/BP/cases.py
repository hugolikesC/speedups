"""Test search terms that fit one document but overrun the next.

An anchor can survive after the start or end of a match has been cut off.
Alternate complete hits with shortened documents, split words between files
and vary the alignment of final hits. Repeated queries and a dense run of
three-byte windows exercise per-file resets even if the search method changes.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    alphabet = [i for i in range(1, 254) if i not in (10, 13)]
    rng.shuffle(alphabet)

    def raw(n):
        return bytes(rng.choices(alphabet, k=n))

    def mixed(terms):
        items = list(terms)
        rng.shuffle(items)
        return tuple(items)

    # One more byte makes even the longest document too short. The next
    # document begins with the missing byte.
    full = b"\x00" + raw(1021) + b"\xfe"
    cuts = tuple(s for n in range(1, 25) for s in (full[:-n], full[n:]))
    files = (full,) + cuts + (b"", full)
    longer = full + b"\x00"
    yield files, mixed(cuts + (full, longer, full, longer, full[:-1] + b"\xff"))

    # The last key exists only across a boundary. All others also fit the index.
    keys = tuple(bytes((0, tag)) + raw(994 + i) + b"\xfe"
                 for i, tag in enumerate(alphabet[:24]))
    left = tuple(key[:-(1 + i % 3)] for i, key in enumerate(keys))
    pieces = tuple(p for key, part in zip(keys, left) for p in (part, key[len(part):]))
    yield (b"\n".join(keys[:-1]),) + pieces, mixed(keys + left + (keys[0], keys[-1]))

    # One-byte differences around a periodic sequence change which prefixes fit.
    cycle = bytes(alphabet[:3])
    run = cycle * 110
    terms = tuple(run[:i] for i in range(1, 321))
    files = (cycle * 5000,) + terms[:12] + terms[-24:] + (run[1:], cycle * 5000)
    yield files, mixed(terms + terms[60:68] + (b"\xff",))

    # One-byte files cannot hold a pair. Duplicate query bits span many words.
    letters = (0, 254, *alphabet[:60])
    singles = tuple(bytes((x,)) for x in letters)
    pairs = tuple(bytes((x, y)) for x in letters for y in letters)
    files = tuple(d for i in range(7) for d in
                  (pairs[i][:1], b"\n".join(pairs[i::7]) * 3, pairs[i][1:], b""))
    base = pairs + singles + (b"\xff",)
    yield files, mixed(base + base[:4096 - len(base)])

    # Same ends, different centres. Test the last legal start at each alignment.
    edge = raw(96)
    panels = tuple(edge + bytes((tag,)) + edge[::-1] for tag in alphabet[:128])
    files = tuple(d for i in range(16) for d in
                  (panels[i][1:], b"\n" * (i % 3) + b"\n".join(panels[i::16]),
                   panels[i][:-1], panels[i]))
    yield files, mixed(panels + panels[:4] + (edge + b"\xff" + edge[::-1],))

    # Every binary triple recurs often before the long hit at the very end.
    a, b = alphabet[60:62]
    block = bytes((a, a, a, b, a, b, b, b))
    binary = tuple(bytes((a, b)[(i >> k) & 1] for k in range(8)) for i in range(256))
    tail = b"\x00" + raw(1022) + b"\xfe"
    suffixes = tuple(tail[i:] for i in range(25))
    files = (tail, tail[:-1], b"", block * 3500 + tail, tail[1:], block, tail)
    yield files, mixed(binary + suffixes + (tail, block, b"\xff"))
