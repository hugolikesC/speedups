"""Independent checks for ordered byte filters and translated footprints."""

import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def log_start(text, pattern):
    # Match the nonempty literal fragments at their original offsets.
    pieces = []
    offset = 0
    for piece in pattern.split(b"?"):
        if piece:
            pieces.append((offset, piece))
        offset += len(piece) + 1
    for start in range(len(text) - len(pattern) + 1):
        if all(text.startswith(piece, start + d) for d, piece in pieces):
            return start
    return -1


def first_row(columns, query):
    # Repeating a field imposes the maximum of its minima.
    floors = {}
    for field, low in query:
        floors[field] = max(low, floors.get(field, 0))
    eligible = set(range(len(columns[0])))
    for field, low in floors.items():
        eligible.intersection_update(i for i, x in enumerate(columns[field]) if x >= low)
    return min(eligible, default=-1)


def by_obstacles(rows, shapes):
    """Subtract the union of forbidden translations from the bounding box."""
    height, width = len(rows), len(rows[0])
    blocked = [(x, y) for y, row in enumerate(rows)
               for x, cell in enumerate(row) if cell == 35]
    answers = []
    for shape in shapes:
        nx = width - max(x for x, _ in shape)
        ny = height - max(y for _, y in shape)
        if min(nx, ny) <= 0:
            answers.append(0)
            continue
        bad = set()
        for bx, by in blocked:
            for dx, dy in shape:
                x, y = bx - dx, by - dy
                if 0 <= x < nx and 0 <= y < ny:
                    bad.add(y * nx + x)
            if len(bad) == nx * ny:
                break
        answers.append(nx * ny - len(bad))
    return tuple(answers)


def reference(payload):
    kind, data, requests = payload
    if kind == "floor":
        return by_obstacles(data, requests)
    query = log_start if kind == "log" else first_row
    return tuple(query(data, q) for q in requests)


def exact(got, want):
    return (type(got) is tuple and len(got) == len(want) and
            all(type(x) is int and x == y for x, y in zip(got, want)))


def verify(fn, payload, want, label):
    got = fn(payload)
    if not exact(got, want):
        kind, data, requests = payload
        if type(got) is tuple:
            for i, (x, y) in enumerate(zip(got, want)):
                if type(x) is not int or x != y:
                    one = kind, data, (requests[i],)
                    single = fn(one)
                    raise AssertionError((label, fn.__name__, kind, "index", i,
                                          "expected", y, "received", x, "type", type(x),
                                          "isolated reply", single, "request", requests[i]))
        raise AssertionError((label, fn.__name__, "wrong result type or length", type(got)))
    return got


def byte_words(alphabet, length):
    return tuple(bytes(xs) for n in range(length + 1) for xs in product(alphabet, repeat=n))


def logs(check):
    words = byte_words((0, 63, 255), 4)
    for i, text in enumerate(words):
        check(("tiny log", i), ("log", text, words))
    text = bytes(range(256))
    check("all bytes", ("log", text, tuple(b"?" + bytes([b]) + b"?" for b in text)))
    check("no patterns", ("log", b"", ()))

    # Hits just before and after band boundaries. The 4096-byte member
    # gives the short patterns a long overlap in the same group.
    for n in (4095, 4096, 4097):
        data = b"\0" * (n - 3) + b"x\ny"
        check(("log cutoff", n), ("log", data,
              (b"x?y", b"?x?", b"??y?", b"?" * n, b"?" * (n + 1), b"", b"x\ny")))

    text = bytearray(16413)
    specs = ((4095, 3), (4096, 5), (4123, 7), (8191, 4097),
             (8192, 4095), (22, 8193), (133, 4096), (16410, 3))
    patterns = []
    for j, (pos, length) in enumerate(specs):
        text[pos] = j + 1
        text[pos + length - 1] = 128 + j
        patterns.append(bytes([j + 1]) + b"?" * (length - 2) + bytes([128 + j]))
    text = bytes(text)
    extra = (b"?\x01???", b"??\x87?", b"???", b"\x00?\xfe", b"")
    for slack in (0, 7, 8):
        extra += (text[:1] + b"?" * (len(text) - slack - 2) + text[-1 - slack:][:1],)
    requests = tuple(patterns) + extra + tuple(reversed(patterns))
    answers = check("cross-band fragments", ("log", text, requests))
    assert answers[:len(specs)] == tuple(p for p, _ in specs)


def catalogs(check):
    atoms = tuple(product(range(2), (0, 1, 2, 255)))
    queries = tuple(q for depth in range(4) for q in product(atoms, repeat=depth))
    for i, cells in enumerate(product((0, 1, 255), repeat=4)):
        cols = bytes(cells[:2]), bytes(cells[2:])
        check(("tiny catalog", i), ("catalog", cols, queries))
    check("empty columns", ("catalog", (b"", b""), queries))
    check("no requests", ("catalog", (b"\x00",), ()))

    for n in (1, 15, 16, 17, 1023, 1024, 4096, 4097, 8201):
        columns = []
        tests = [(), ((0, 0),)]
        for field, index in enumerate((0, 15, 16, 4095, 4096, 8191, 8192, n - 1)):
            col = bytearray(n)
            if index < n:
                col[index] = 255
            columns.append(bytes(col))
            tests.extend((((field, 255),), ((field, 1), (field, 255)),
                          ((field, 254), (0, 0), (field, 1))))
        tests.extend((((0, 1), (4, 1)), ((6, 255), (5, 255))))
        q = tuple(tests)
        p = check(("row boundaries", n), ("catalog", tuple(columns), q))
        q2 = tuple(t[::-1] + t for t in reversed(q))
        p2 = check(("permuted minima", n), ("catalog", tuple(columns), q2))
        assert p2 == p[::-1]


def small_floors(check):
    cells = tuple(product(range(3), range(2)))
    shapes = []
    for used in product((False, True), repeat=len(cells)):
        points = [p for p, keep in zip(cells, used) if keep]
        if points:
            left = min(x for x, _ in points)
            top = min(y for _, y in points)
            shapes.append(tuple((x - left, y - top) for x, y in points))
    shapes.extend((((0, 1), (2, 0)), ((0, 0), (0, 0)), ((0, 0), (1 << 80, 0)),
                   ((0, 0), (0, 1 << 80))))
    shapes = tuple(shapes)
    transposed = tuple(tuple((y, x) for x, y in reversed(s)) for s in shapes)
    for i, cells in enumerate(product(b".#", repeat=6)):
        board = (bytes(cells[:3]), bytes(cells[3:]))
        reply = check(("tiny board", i), ("floor", board, shapes))
        other = tuple(bytes(col) for col in zip(*board))
        r2 = check(("transpose", i), ("floor", other, transposed))
        assert reply == r2
    check("no footprints", ("floor", (b".",), ()))


def band_floors(check):
    rows = [b"....."] * 1701
    for y in (0, 818, 819, 820, 1637, 1638, 1700):
        rows[y] = b"#...#" if y % 2 else b"##..."
    shapes = tuple(((4, 0), (0, dy), (2, dy // 2))
                   for dy in (0, 1, 817, 818, 819, 820, 1023, 1024, 1699, 1700, 1701))
    check("vertical overlap", ("floor", tuple(rows), shapes + shapes[::-1]))
    rows = (b"#" + b"." * 4096, b"." * 4097, b"." * 4096 + b"#")
    shapes = (((0, 1), (4096, 0)), ((0, 0), (4097, 1)), ((0, 0), (0, 2)),
              ((1, 0), (0, 1)), ((0, 0),), ((0, 1), (0, 0)))
    check("one row per band", ("floor", rows, shapes))


def square_family(check):
    # One obstacle, unique offsets, and at least one surviving start even
    # after the final intersection. Each first band spans the entire board.
    for m, w in ((2, 3), (8, 9), (16, 17), (32, 33), (32, 64), (64, 65)):
        board = (b"#" + b"." * (w - 1),) + (b"." * w,) * (w - 1)
        square = tuple(product(range(m), repeat=2))
        got = check(("corner obstacle", m, w), ("floor", board, (square,)))
        assert got == ((w - m + 1) ** 2 - 1,)
        # Logical bit lengths of distinct shifted integers retained in
        # the first band, excluding the dictionaries and all temporaries.
        bits = sum(w * w - dx - w * dy for dx, dy in square)
        assert 2 * bits == m * m * (2 * w * w - (m - 1) * (w + 1))
        print("side", w, "offsets", len(square), "placements", got[0],
              "derived aligned bits", bits, "obstacle-offset pairs", len(square))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected the original and revised module paths")
    direct = load("original", sys.argv[1]).direct
    improved = load("revised", sys.argv[2]).improved
    retained = []

    def check(label, job):
        want = reference(job)
        a = verify(direct, job, want, label)
        b = verify(improved, job, want, label)
        retained.append((label, a, b, want))
        return want

    logs(check)
    catalogs(check)
    small_floors(check)
    band_floors(check)
    square_family(check)
    total = 0
    for label, a, b, want in retained:
        if not exact(a, want) or not exact(b, want):
            raise AssertionError((label, "saved result changed"))
        total += len(want)
    print("verified", len(retained), "jobs and", total, "answers including retained replies")


if __name__ == "__main__":
    main()
