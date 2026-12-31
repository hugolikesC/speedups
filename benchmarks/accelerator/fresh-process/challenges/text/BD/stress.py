"""Overlapping binary word counts with varying numbers of distinct words."""


def _one_word(text, word, count):
    n = len(text)
    m = len(word)
    edges = (
        (0, n), (n, n), (0, m - 1), (0, m), (0, m + 1),
        (n - m, n), (n - m + 1, n), (1, n - 1),
    )
    wide = tuple(
        (37 * i % (n // 4), n - 53 * i % (n // 4 + 1))
        for i in range(count - len(edges))
    )
    return tuple((l, r, word) for l, r in edges + wide)


def cases():
    yield "empty-text", b"", ((0, 0, b"\0"), (0, 0, b"\xff" * 64))
    yield "no-queries", b"\xff\0\xff", ()

    yield "tiny-overlap", b"\xff" * 5, tuple(
        (l, r, b"\xff" * 3) for l in range(6) for r in range(l, 6)
    )

    word = b"\0\xff" * 32
    text = b"\xff" + word
    yield "exact-fit", text, (
        (0, 65, word), (0, 64, word), (1, 65, word), (1, 64, word),
        (0, 65, word[::-1]), (1, 65, word[::-1]), (0, 65, word),
    )

    text = b"\0" * 4096
    yield "dense-64", text, _one_word(text, b"\0" * 64, 240)

    # Three full matches at 1024-byte intervals. Two other markers follow
    # only 62 zero bytes, one short of the required run.
    word = b"\0" * 63 + b"\xff"
    gap = b"\0" * 62 + b"\xff" + b"\0" * 897
    text = (word + gap) * 2 + word
    requests = _one_word(text, word, 137)
    yield "near-tail", text, requests
    n = len(text)
    yield "near-head", text[::-1], tuple(
        (n - r, n - l, w[::-1]) for l, r, w in requests
    )

    # Hold the text, windows and total request count fixed. Word zero
    # is absent and the 65th word occupies the last complete block.
    words = tuple(b"\xff" * 63 + bytes((i,)) for i in range(65))
    text = b"".join(words[1:])
    windows = (
        tuple((0, len(text), i) for i in range(65))
        + tuple((64 * (i - 1), len(text), i) for i in range(64, 0, -1))
        + tuple((0, 64 * i - 1, i) for i in range(1, 65))
    )
    for size in (63, 64, 65):
        yield f"words-{size}", text, tuple(
            (l, r, words[i % size]) for l, r, i in windows
        )

    text = b"\0\xff" * 1536 + b"\0"
    phases = tuple(text[p:p + m] for m in range(1, 65) for p in (0, 1))
    yield "periodic-128", text, (
        tuple((0, len(text), w) for w in phases)
        + tuple((i, len(text) - i % 29, phases[41 * i % 128]) for i in range(80))
    )

    text = bytes(range(256)) * 4
    yield "byte-240", text, tuple(
        (11 * i % 251, len(text) - 17 * i % 253, bytes(((255 - 97 * i) % 256,)))
        for i in range(240)
    )
