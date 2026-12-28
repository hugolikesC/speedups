"""Count CR, LF and CRLF terminators in revisions of generated Python source."""

from random import Random


def _count(data, start, stop):
    cr = data.count(b"\r", start, stop)
    lf = data.count(b"\n", start, stop)
    if cr and lf:
        return cr + lf - data.count(b"\r\n", start, stop)
    return cr + lf


def scan(data):
    if not data:
        return None
    return _count(data, 0, len(data)), data[0] == 10, data[-1] == 13


def merge(left, right):
    if left is None:
        return right
    if right is None:
        return left
    pair = left[2] and right[1]
    return left[0] + right[0] - pair, left[1], right[2]


def _update(old, new, count):
    n, m = len(old), len(new)
    # One probe alone cannot cover more than half the old snapshot.
    if min(n, m) < 4096 or 2 * m <= n:
        return _count(new, 0, m)

    # Verify disjoint matching ends. Each successful probe consumes at
    # most half the remaining shorter input.
    left = right = 0
    step = min(n, m) // 2
    while step >= 1024:
        if new.startswith(old[left:left + step], left):
            left += step
        elif new.endswith(old[n - right - step:n - right], 0, m - right):
            right += step
        else:
            break
        step //= 2

    # Here the two interiors together are at least as long as the new input.
    if 2 * (left + right) <= n:
        return _count(new, 0, m)

    # Include one matching byte on either side so every crossing CRLF
    # is counted in the windows. Equal exterior contributions cancel.
    start = max(0, left - 1)
    trim = max(0, right - 1)
    return count - _count(old, start, n - trim) + _count(new, start, m - trim)


class _Counter:
    def __init__(self):
        self.data = b""
        self.count = 0

    def apply(self, data):
        if data != self.data:
            self.count = _update(self.data, data, self.count)
            self.data = data
        if not data:
            return None
        return self.count, data[0] == 10, data[-1] == 13


def special(scan, merge):
    """Specialized for the exact summary above, independent of the callbacks."""
    return _Counter()


def cases(seed):
    rand = Random(seed).random
    endings = (b"\n", b"\r\n", b"\r")

    def pick(limit):
        return int(rand() * limit)

    def stroke(index, nl):
        lines = [b"def stroke_%03d(pen):" % index]
        for j in range(10 + pick(6)):
            verb = b"line_to" if j else b"move_to"
            lines.append(b"    pen.%s(%d, %d)" % (verb, pick(1000), pick(1000)))
        return nl.join(lines + [b"    pen.close()", b"", b""])

    # Start with source assembled from runs of functions of different origins.
    parts = [stroke(i, endings[(i // 30) % 3]) for i in range(180)]
    documents = [b"".join(parts)]
    for edit in range(1, 65):
        if edit % 16 == 0:
            # Save with a single line-ending convention.
            nl = endings[(edit // 16 - 1) % 3]
            parts = [nl.join(p.splitlines()) + nl for p in parts]
        elif edit % 4 == 0:
            # Paste either one new stroke or a larger run from another export.
            size = 32 + pick(48) if edit % 8 == 0 else 1
            pos = pick(len(parts) - size + 1)
            nl = endings[pick(3)]
            parts[pos:pos + size] = [stroke(i, nl) for i in range(pos, pos + size)]
        elif edit % 2 == 0:
            # Change one coordinate without changing the document length.
            pos = pick(len(parts))
            p = parts[pos]
            k = p.index(b")", p.index(b"move_to")) - 1
            digit = (p[k] - 48 + 1 + pick(9)) % 10
            parts[pos] = p[:k] + b"%d" % digit + p[k + 1:]
        else:
            # Toggle compact and wrapped argument lists in a selection.
            size = 1 + pick(6)
            pos = pick(len(parts) - size + 1)
            for i in range(pos, pos + size):
                p = parts[i]
                nl = b"\r\n" if p.endswith(b"\r\n") else p[-1:]
                wrap = b"," + nl + b"            "
                parts[i] = p.replace(wrap, b", ") if wrap in p else p.replace(b", ", wrap)
        documents.append(b"".join(parts))
    return {"source-newlines": (scan, merge, documents)}
