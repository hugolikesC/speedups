"""Count literal TODO: tags in successive byte snapshots of source code."""

from random import Random


_TAG = b"TODO:"
_EDGE = len(_TAG) - 1
_GRAIN = 1024


def scan(data):
    return data.count(_TAG), data[:_EDGE], data[-_EDGE:]


def merge(left, right):
    a, first_a, last_a = left
    b, first_b, last_b = right
    return (
        a + b + (last_a + first_b).count(_TAG),
        (first_a + first_b)[:_EDGE],
        (last_a + last_b)[-_EDGE:],
    )


def _update(old, count, data):
    m, n = len(old), len(data)
    span = min(m, n)
    if span < 8 * _GRAIN or m >= 2 * n:
        return data.count(_TAG)

    # Certify disjoint ends, first trying all but a small edit at either end.
    # Slices of the view do not copy the old document.
    view = memoryview(old)
    prefix = suffix = 0
    step = span - _GRAIN
    while step >= _GRAIN:
        if prefix + suffix + step <= span and data.startswith(
            view[prefix:prefix + step], prefix
        ):
            prefix += step
        if prefix + suffix + step <= span and data.endswith(
            view[m - suffix - step:m - suffix], 0, n - suffix
        ):
            suffix += step
        if span - prefix - suffix <= _GRAIN:
            break
        step //= 2

    # Prefer one full scan if the two changed windows would be too large.
    if 2 * (prefix + suffix) <= m:
        return data.count(_TAG)

    # Exclude exactly the matches wholly inside the two certified ends.
    start = max(0, prefix - _EDGE)
    stop_old = m - suffix + _EDGE
    stop_new = n - suffix + _EDGE
    return (count - old.count(_TAG, start, stop_old)
            + data.count(_TAG, start, stop_new))


class _Counter:
    def __init__(self):
        self._old = b""
        self._count = 0

    def apply(self, data):
        count = _update(self._old, self._count, data)
        self._old = data
        self._count = count
        return count, data[:_EDGE], data[-_EDGE:]


def special(scan, merge):
    """Use the known tag semantics directly, without invoking callbacks."""
    return _Counter()


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    serial = 0

    def function(note=None):
        nonlocal serial
        serial += 1
        if note is None:
            note = b""
            if draw(4) == 0:
                note = (b"  # TODO: handle zero", b"  # TODO check units",
                        b"  # round down")[draw(3)]
        return (b"def scale_%04d(x):\n    return (x * %d + %d) // %d%s\n\n"
                % (serial, 1 + draw(999), draw(100), 1 + draw(999), note))

    source = [function() for _ in range(1024)]
    documents = [b"".join(source)]
    notes = (b"  # TODO  check bounds", b"  # TODO: check bounds")
    for turn in range(21):
        size = 1 + draw(8) if turn % 2 == 0 else 96 + draw(161)
        # Insert a section, change one punctuation byte, then remove an
        # adjacent old section. Indices for removal refer to the expanded list.
        if turn % 3 == 0:
            insert, edit, remove = 0, 0, size
        elif turn % 3 == 1:
            insert, edit, remove = len(source), size - 1, len(source) - size
        else:
            insert = 256 + draw(513)
            edit, remove = draw(size), insert + size
        mark = draw(2)
        source[insert:insert] = [
            function(notes[mark] if i == edit else None) for i in range(size)
        ]
        documents.append(b"".join(source))
        pos = insert + edit
        source[pos] = source[pos].replace(notes[mark], notes[1 - mark])
        documents.append(b"".join(source))
        del source[remove:remove + size]
        documents.append(b"".join(source))

    return {"todo-edits": (scan, merge, documents)}
