"""Four-byte records whose last byte is also the end of a file.

A strided search can skip the last legal start or read a partial window.
Vary the alignment, keep three bytes of a near miss, and split records
across files. Repeated queries and longer suffixes share the last byte.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    tags = tuple(bytes((0, 32 + n // 64, 32 + n % 64, 255))
                 for n in rng.sample(range(4096), 4096))

    # Every alignment modulo 64, with just one complete record per file.
    files = tuple(b"." * (508 + i) + tags[i] for i in range(64))
    yield files, tags[:128]

    # Frequent three-byte prefixes. Only the last byte and case distinguish
    # the final marker from the other markers in the file.
    alphabet = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    endings = rng.sample(alphabet + b"\x00\xff", 64)
    markers = tuple(prefix + bytes([c]) for c in endings for prefix in (b"END", b"end"))
    files = tuple(b"END?end?" * 128 + b" " * i + marker
                  for i, marker in enumerate(markers[:32]))
    yield files, markers

    # Now vary the first byte. Follow a long file with complete four-byte
    # files and short fragments that lack exactly one byte.
    tail = b"\xff\x00\xff"
    codes = tuple(bytes([c]) + tail for c in endings)
    files = [(b"?" + tail) * 8191 + codes[0]]
    for code in codes[1:22]:
        files.extend((code, code[:-1], code[1:]))
    yield tuple(files), codes

    # For each split, a real copy occurs two documents after the false start.
    files = []
    for i, tag in enumerate(tags[:16]):
        cut = 1 + i % 3
        files.extend((b" " * 900 + tag[:cut], tag[cut:],
                      b" " * (900 + i) + tag, b""))
    yield tuple(files), tags[:48] + (b"\x00", b"\xff", tags[0], tags[15])

    # Replicate a tag across distant output words, alternating hits on the
    # duplicate with hits on its immediate neighbours in the query list.
    words = list(tags)
    files = []
    for boundary in (64, 128, 256, 512, 1024, 2048, 4096):
        words[boundary - 1] = tags[0]
        for tag in words[boundary - 2:boundary + 1]:
            decoy = tag[:3] + b"\x7f"
            files.append(decoy * 384 + b"." * len(files) + tag)
    yield tuple(files), tuple(words)

    # A four-byte match also completes a chain of longer suffixes. Alternate
    # the last byte so no match can carry over from the preceding file.
    block = bytes(rng.choice(alphabet) for _ in range(1020)) + tags[0]
    words = tuple(block[-k:] for k in range(1, 301))
    words += (block[-4:], block[1:], block, block[:-1] + b"\xfe")
    files = tuple(b"-" * i + (block if i % 2 == 0 else block[:-1] + b"!")
                  for i in range(32))
    yield files, words
