"""Many paths through a byte trie share the same chain of suffixes."""

from random import Random


def _suffixes(word):
    return tuple(word[-size:] for size in range(1, len(word) + 1))


def cases(seed):
    rng = Random(seed)
    heads = tuple(bytes([v]) for v in rng.sample(range(1, 254), 64))
    a, b, missing = b"\x00", b"\xff", b"\xfe"

    # Unrelated initial bytes, then a long shared tail. Reverse the order.
    tail = a * 144 + b
    paths = tuple(h + tail for h in heads)
    files = (b"".join(paths) * 2, tail, b"", b"".join(reversed(paths)), tail[-31:])
    yield files, _suffixes(tail) + paths + (missing + tail,)

    # Leave the longer paths unfinished exactly where a suffix is complete.
    tail = (a + b) * 96
    paths = tuple(h + h + tail for h in heads)
    files = (b"".join(paths), b"".join(reversed(paths)), tail, tail[:-1])
    yield files, _suffixes(tail) + tuple(path + missing for path in paths)

    # All common pairs occur early. Long runs first appear late in a file.
    terms = tuple(p + a * k + b for k in range(1, 129) for p in (b"", b, a + b))
    busy = (a + a + b) * 7000 + b"".join(heads[:5])
    late = a + b + a * 128 + b
    yield (busy + late, busy, b"", late + busy, late[:-1]), terms + (b, late, missing)

    # Split the last byte off each path, then provide complete controls.
    tail = b"".join(heads) * 3 + a * 12 + b
    parts = tuple(piece for h in heads for piece in (h + tail[:-1], b))
    files = parts + parts[:60] + (tail, heads[0] + tail, b"", b"")
    yield files, _suffixes(tail) + tuple(h + tail for h in heads) + (missing,)

    # Maximum length paths and overlapping terminal suffixes near both ends.
    tail = (a + b) * 511 + a
    paths = tuple(h + tail for h in heads[:22])
    terms = _suffixes(tail[-64:]) + tuple(tail[i:] for i in range(32))
    files = (b"".join(paths), paths[-1][:-1], tail, paths[0], paths[-1])
    yield files, terms + paths + (paths[0], paths[-1], missing)

    # Different duplicate positions and different first hits across 192 rows.
    tail = b"".join(heads) + a * 32 + b
    group = _suffixes(tail) + tuple(h + tail for h in heads) + (missing,)
    files = tuple(a * (i % 31) + heads[i % 64] + tail for i in range(192))
    yield files, (group * 4)[:640]

    # A wide fork with alternative continuations after the shared terminal.
    tail = a * 21 + b
    paths = tuple(bytes([v]) + tail for v in rng.sample(range(1, 254), 253))
    files = (b"".join(paths) * 5, b.join(reversed(paths)), tail, paths[0])
    yield files, paths + _suffixes(tail) + tuple(p + b for p in paths) + (missing,)

    # Multiple grandchildren lead first to a parent word and then to the tail.
    tail = a * 72 + b
    parents = tuple(h + tail for h in heads[:32])
    children = tuple(h + parent for parent in parents for h in heads[32:40])
    files = (b"".join(children), b"".join(parents), tail, b"".join(children[::8]))
    yield files, children + parents + _suffixes(tail) + (missing + tail,)
