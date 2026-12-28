"""Count zero bytes in a sequence of mostly independent binary buffers."""

import random


def _scan(data):
    return data.count(b"\x00")


def _merge(left, right):
    return left + right


class _Counter:
    __slots__ = ()
    apply = staticmethod(_scan)


def special(scan, merge):
    """Use the known zero-count semantics directly, without retaining buffers."""
    return _Counter()


def _buffer(rng, size):
    # Take six bytes per random() draw to use its version-stable stream.
    return b"".join(
        int(rng.random() * (1 << 48)).to_bytes(6, "little")
        for _ in range((size + 5) // 6)
    )[:size]


def cases(seed):
    rng = random.Random(seed)
    documents = []
    for i in range(64):
        if i % 4 == 0:
            size = 16384 + int(rng.random() * 4096)
        if i in (11, 31, 51):
            previous = documents[-1]
            pos = int(rng.random() * len(previous))
            if i == 31:
                data = previous[:pos] + b"\x00" + previous[pos:]
            else:
                replacement = b"\x00" if previous[pos] else b"\x01"
                data = previous[:pos] + replacement + previous[pos + 1:]
        else:
            data = _buffer(rng, size)
        documents.append(data)
    return {"binary-zero-count": (_scan, _merge, documents)}
