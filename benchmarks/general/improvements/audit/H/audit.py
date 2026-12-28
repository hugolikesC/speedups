"""Differential tests and a local experiment for equal projected byte tables."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def gather(order, fields):
    return tuple(bytes(row[i] for i in order) for row in fields)


def reference(payload):
    kind, arg, fields = payload
    if kind == "picklist":
        return gather(arg, fields)
    if kind == "resize":
        if not fields:
            return ()
        width = len(fields[0])
        # The half-unit discarded for odd width cannot change the quotient.
        at = width // 2
        order = []
        for _ in range(arg):
            order.append(at // arg)
            at += width
        return gather(order, fields)
    if kind == "finish":
        pairs = sorted((time, i) for i, time in enumerate(arg))
        order = tuple(i for _, i in pairs)
        return order, tuple(time for time, _ in pairs), gather(order, fields)
    if kind == "calendar":
        day, closed = arg
        active = []
        for i, flag in enumerate(closed):
            if day in (0, 1, 2, 3, 4) and not flag:
                active.append(i)
            day = 0 if day == 6 else day + 1
        return tuple(active), gather(active, fields)
    raise ValueError(kind)


def pooled(order, fields):
    """Experiment restricted to at most 256 distinct source positions."""
    ranks = {pos: j for j, pos in enumerate(dict.fromkeys(order))}
    if len(ranks) > 256:
        raise ValueError("too many positions for one table")
    codes = bytes(ranks[pos] for pos in order)
    pool = {}
    results = []
    for row in fields:
        table = bytes(row[pos] for pos in ranks)
        projected = pool.get(table)
        if projected is None:
            projected = codes.translate(table.ljust(256, b"\x00"))
            pool[table] = projected
        results.append(projected)
    return tuple(results), len(pool)


def compare(got, expected, label, path=()):
    if type(got) is not type(expected):
        raise AssertionError((label, path, type(got), type(expected)))
    if isinstance(expected, tuple):
        if len(got) != len(expected):
            raise AssertionError((label, path, len(got), len(expected)))
        for j, (a, b) in enumerate(zip(got, expected)):
            compare(a, b, label, path + (j,))
    elif got != expected:
        if isinstance(expected, bytes):
            k = next((i for i, (a, b) in enumerate(zip(got, expected)) if a != b),
                     min(len(got), len(expected)))
            raise AssertionError((label, path, k, got[k:k+8], expected[k:k+8]))
        raise AssertionError((label, path, got, expected))


def columns(width, count=3):
    # The first two fields jointly distinguish every source index tested.
    fields = [bytes(i & 255 for i in range(width)), bytes(i >> 8 for i in range(width))]
    for j in range(2, count):
        fields.append(bytes((i * (j + 1) + 29 * j + (i >> 8)) & 255 for i in range(width)))
    return tuple(fields[:count])


def cases():
    for kind, arg in (("finish", ()), ("calendar", (6, b"")), ("picklist", ()),
                      ("resize", 0)):
        yield "empty", (kind, arg, ())
        yield "empty-width", (kind, arg, (b"", b""))
    yield "no-raster", ("resize", 7, ())

    # All words through length four over the two sides of a page boundary.
    fields = columns(513)
    for length in range(5):
        for order in product((0, 255, 256, 512), repeat=length):
            yield "small-order", ("picklist", order, fields)
    for step in (-8, -1, 1, 8):
        order = tuple(range(512, -1, step) if step < 0 else range(0, 513, step))
        yield "stride", ("picklist", order, fields)
        yield "false-stride", ("picklist", order[:12] + (99,) + order[13:], fields)

    for n in (47, 48, 49, 95, 96, 97):
        order = (512,) + tuple(i % 2 for i in range(n - 1))
        yield "outlier", ("picklist", order, fields)
    for d in (255, 256, 257):
        motif = tuple((j % 2) * 512 + j // 2 for j in range(d))
        order = (0, 512) * 512 + motif
        yield "late-distinct", ("picklist", order, columns(1024, 9))

    fields = columns(4)
    for times in product(range(3), repeat=4):
        yield "stable-ties", ("finish", times, fields)
    # Ties produce alternating distant positions and exercise partial word batches.
    times = tuple(i % 257 for i in range(514))
    for count in (1, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 15, 16, 17):
        yield "lanes", ("finish", times, columns(514, count))

    for weekday in range(7):
        for mask in product((0, 255), repeat=6):
            yield "six-days", ("calendar", (weekday, bytes(mask)), columns(6))
    for n in (255, 256, 257, 511, 512, 513, 769):
        for closed in (bytes(n), bytes([1]) * n, tuple(i % 41 != 0 for i in range(n)),
                       bytes(128 if i % 9 == 0 else 0 for i in range(n))):
            yield "calendar-pages", ("calendar", (3, closed), columns(n))

    widths = (1, 2, 17, 255, 256, 257, 511, 512, 513, 767, 768, 769,
              1023, 1024, 1025, 1536, 2047, 2048, 2049, 4095, 4096, 4097)
    for w in widths:
        fields = columns(w, 2)
        sizes = {0, 1, 2, 15, 16, 17, 127, 128, 129, 255, 256, 257, 383, 513,
                 w - 1, w, w + 1, max(0, w // 16 - 1), w // 16, w // 16 + 1,
                 3 * w // 2, 5 * w // 4}
        for n in sorted(sizes):
            yield "centres", ("resize", n, fields)


def classes(count, salt):
    # Distinct fields have a unique private byte outside the query. Selected
    # tables agree except at one position, whose value names the class.
    positions = tuple(257 * j for j in range(8))
    order = tuple(positions[(i + i // 17 + 3 * (i // 31)) % 8] for i in range(4096))
    fields = []
    for j in range(24):
        row = bytearray(2048)
        row[1] = (j + salt) % 256
        for rank, pos in enumerate(positions):
            row[pos] = 32 + rank
        row[positions[-1]] += j % count
        fields.append(bytes(row))
    assert len(set(fields)) == len(fields)
    assert len(set(order)) == 8
    assert all(abs(a - b) >= 256 for a, b in zip(order, order[1:]))
    return "picklist", order, tuple(fields)


def objects(rows):
    distinct = []
    for row in rows:
        if all(row is not seen for seen in distinct):
            distinct.append(row)
    return len(distinct)


def main():
    if len(argv) != 3:
        raise SystemExit("Expected trial.py and improved.py as arguments")
    direct = load("trial", argv[1]).direct
    improved = load("improved", argv[2]).improved
    retained = []
    counts = {}

    def check(label, job):
        expected = reference(job)
        label = label, len(retained)
        original = direct(job)
        candidate = improved(job)
        compare(original, expected, ("direct", label))
        compare(candidate, expected, ("improved", label))
        replies = [original, candidate]
        if job[0] == "picklist" and len(set(job[1])) <= 256:
            shared, size = pooled(job[1], job[2])
            compare(shared, expected, ("pooled", label))
            assert size == len(set(expected))
            replies.append(shared)
        retained.append((label, replies, expected))
        counts[job[0]] = counts.get(job[0], 0) + 1
        return replies

    for label, job in cases():
        check(label, job)

    for count in (1, 3, 24):
        job = classes(count, 0)
        _, candidate, shared = check(f"classes-{count}", job)
        other = check(f"edited-private-{count}", classes(count, 128))
        compare(other[1], candidate, "private bytes changed")
        assert len(set(shared)) == count
        print("classes", count, "distinct byte objects, improved and pooled",
              objects(candidate), objects(shared))
        # Reverse both axes. The same fields must remain equivalent.
        changed = ("picklist", job[1][::-1], job[2][::-1])
        reversed_rows = check(f"reversed-{count}", changed)[1]
        compare(reversed_rows, tuple(row[::-1] for row in candidate[::-1]), "reversed axes")

    for label, replies, expected in reversed(retained):
        for j, reply in enumerate(replies):
            compare(reply, expected, ("retained", label, j))
    print("jobs", counts, "total", len(retained),
          "rechecked replies", sum(len(replies) for _, replies, _ in retained))


if __name__ == "__main__":
    main()
