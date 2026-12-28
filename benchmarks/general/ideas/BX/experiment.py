"""Repair first-match results after single-cell writes. See idea.md."""


def _plain(data, writes, find, key, out):
    for i, x in writes:
        data[i] = x
        out.append(find(key))
    return out


def direct(data, writes, find, key):
    return _plain(data, writes, find, key, [find(key)])


def repair(data, writes, find, key, width, floor=32):
    hit = find(key)
    out = [hit]
    # Use the initial answer to choose a loop without sampling future writes.
    if floor and (len(data) - 2 * width + 1 <= floor or 0 <= hit < floor):
        return _plain(data, writes, find, key, out)

    if width == 1:
        # Here the predicate is exactly cell == key.
        for i, x in writes:
            data[i] = x
            if x == key:
                if hit < 0 or i < hit:
                    hit = i
            elif i == hit:
                hit = find(key, i + 1)
            out.append(hit)
    else:
        back = width - 1
        for i, x in writes:
            data[i] = x
            if hit < 0 or i < hit:
                # The previous hit, if present, is still a witness.
                left = i - back
                new = find(key, 0 if left < 0 else left, i + width)
                if new >= 0:
                    hit = new
            elif i < hit + width:
                # Lost the witness. One suffix scan covers both repair and refill.
                left = i - back
                hit = find(key, 0 if left < 0 else left)
            out.append(hit)
    return out


def jumps(data):
    """First adjacent change strictly over a threshold."""
    n = len(data)

    def find(limit, start=0, stop=n):
        for j in range(start, min(n, stop) - 1):
            if abs(data[j] - data[j + 1]) > limit:
                return j
        return -1

    return find


def examples():
    n, r = 4096, 256
    # A terminal zero on the slot list denotes the option of growing it.
    edits = tuple((i * 37 % (n - 1), 1 + i % 5) for i in range(r))
    yield "slots", [7] * (n - 1) + [0], edits, list_index, 0, 1
    yield "pixels", bytearray(n), edits, byte_find, 255, 1
    delimiter = b"\r\n\r\n"
    records = bytearray(n)
    records[1024:1028] = records[3072:3076] = delimiter
    patches = tuple(pair for j in range(r // 4) for pair in (
        (1025, 120), (n - 1, j), (1025, 10), (0, j)))
    yield "records", records, patches, byte_find, delimiter, 4
    yield "sensors", [0] * n, edits, jumps, 8, 2

    # Moving witnesses, including a long series of suffix searches.
    yield "drop-head", [0] * n, drop_at(0, r), list_index, 0, 1
    yield "churn", [7] * (n - r) + [0] * r, drop_at(n - r, r - 1), list_index, 0, 1
    toggle = tuple((0, i % 2) for i in range(r))
    yield "hot-front", bytearray([1, 1]) + bytearray(n - 2), toggle, byte_find, 1, 1
    yield "front-gone", bytearray([255]) + bytearray(n - 1), edits, byte_find, 255, 1
    yield "new-jump", [0] * n, tuple((0, 9 + i % 2) for i in range(r)), jumps, 8, 2

    # A wide predicate can make the repair window as large as the whole search.
    middle = tuple((n // 2, 1 + i % 2) for i in range(r))
    width = n // 2 + 1
    yield "wide-miss", bytearray(n), middle, byte_find, b"x" * width, width
    tiny = tuple((0, 1 + i % 2) for i in range(r))
    yield "tiny-slot", [7, 0], tiny, list_index, 0, 1
    for size in (4, 16, 32, 64, 256):
        small = tuple((i % size, i % 13) for i in range(r))
        yield "bytes-" + str(size), bytearray(size), small, byte_find, 255, 1


def list_index(data):
    return data.index


def byte_find(data):
    return data.find


def drop_at(first, count):
    return tuple((first + i, 1) for i in range(count))


class Audit:
    """Count finder calls and logical candidate positions outside the fast path."""

    def __init__(self, find, n, width):
        self.find = find
        self.n = n
        self.width = width
        self.setup = self.full = self.local = self.suffix = self.positions = 0
        self.first = True

    def __call__(self, key, *bounds):
        answer = self.find(key, *bounds)
        lo = bounds[0] if bounds else 0
        hi = min(bounds[1], self.n) if len(bounds) == 2 else self.n
        end = answer + 1 if answer >= 0 else hi - self.width + 1
        span = max(0, end - lo)
        if self.first:
            self.setup = span
            self.first = False
        else:
            self.positions += span
            if not bounds:
                self.full += 1
            elif len(bounds) == 1:
                self.suffix += 1
            else:
                self.local += 1
        return answer


def guard_counts(writes, key, width, out, log):
    """Replay branch counts from the *direct* answers, outside the algorithm."""
    if log.full:
        return 0, 0
    compares = adds = 0
    for (i, x), h in zip(writes, out):
        if width == 1:
            compares += 2 + (x == key and h >= 0)
            adds += (x != key and i == h)
            continue
        compares += 1 + (h >= 0)
        if h < 0 or i < h:
            compares += 2
            adds += 2
        else:
            compares += 1
            adds += 1
            if i < h + width:
                compares += 1
                adds += 1
    return compares, adds


def demo():
    print("case writes initial direct | floor full local suffix repaired comparisons offsets")
    for name, data, writes, bind, key, width in examples():
        base = data.copy()
        ref = Audit(bind(base), len(base), width)
        expected = direct(base, writes, ref, key)
        assert ref.full == len(writes)
        for floor in (0, 32):
            buf = data.copy()
            log = Audit(bind(buf), len(buf), width)
            out = repair(buf, iter(writes), log, key, width, floor)
            assert out == expected and buf == base and log.setup == ref.setup
            counts = guard_counts(writes, key, width, expected, log)
            print(name, len(writes), ref.setup, ref.positions, "|", floor,
                  log.full, log.local, log.suffix, log.positions, *counts)


if __name__ == "__main__":
    demo()
