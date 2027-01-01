"""Literal searches where a single byte at one end decides the match."""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Term width, distinct endpoints, total queries, long file size,
    # and how many short documents to search after it.
    for width, count, queries, size, extra in (
        (7, 224, 640, 18000, 183),
        (64, 192, 257, 65536, 0),
        (257, 164, 224, 24000, 55),
        (1024, 48, 60, 32768, 14),
    ):
        left = rng.randint(1, width - 4)
        body = bytes(left) + b"\xff\n" + bytes(width - 3 - left)
        keys = rng.sample(range(1, 252), count)
        group = [bytes((key,)) + body for key in keys]
        first, last, missing = group[0], group[1], group[-1]

        # Every leading pair is common here, but the interior marker is absent.
        pairs = b"".join(bytes((key, 0)) for key in keys)
        primer = pairs * (8192 // len(pairs))

        # One genuine match before the repeated near misses and one at EOF.
        decoy = b"\xfd" + body
        middle = (decoy * (size // width))[:size - 2 * width]
        long_file = first + middle + last
        files = [primer, first, long_file, first, b"", first[:-1], first[1:]]
        for i in range(extra):
            word = group[rng.randrange(2, count - 1)]
            if i % 3 == 0:
                files.append(word + decoy)
            elif i % 3 == 1:
                files.append(decoy + word)
            else:
                files.append(word + word)

        # Split an otherwise absent term across the last two documents.
        files.extend((missing[:1], missing[1:]))
        words = group + [body, b"\xff\n", b"\x00", b"\xfe", first, missing, last]
        words.extend(group[i % count] for i in range(queries - len(words)))
        yield tuple(files), tuple(words)

        # Mirror the bytes and the split so the distinguishing byte is last.
        mirrored = [doc[::-1] for doc in files[:-2]]
        mirrored.extend((missing[1:][::-1], missing[:1]))
        yield tuple(mirrored), tuple(word[::-1] for word in words)
