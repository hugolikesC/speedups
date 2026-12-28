"""Point-edit audit, including a fixed-heading route update experiment."""

import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reference(payload):
    """Recompute each answer from raw rows without incremental summaries."""
    tag, initial, edits = payload
    rows = list(initial)
    answers = []
    for index, change in edits:
        rows[index] = change
        if tag == "text":
            stack = []
            closes = 0
            for c in rows:
                if c == "(":
                    stack.append(c)
                elif c == ")":
                    if stack:
                        stack.pop()
                    else:
                        closes += 1
            answers.append((closes, len(stack)))
        elif tag == "route":
            x = y = 0
            a, b = 1, 0
            for turns, u, v in rows:
                x += u * a - v * b
                y += u * b + v * a
                for _ in range(turns):
                    a, b = -b, a
            direction = ((1, 0), (0, 1), (-1, 0), (0, -1)).index((a, b))
            answers.append((direction, x, y))
        else:
            assert tag == "roster"
            counts = {}
            for mask in rows:
                while mask:
                    hour = mask & -mask
                    counts[hour] = counts.get(hour, 0) + 1
                    mask -= hour
            answers.append((sum(counts), sum(h for h, count in counts.items() if count > 1)))
    return tuple(answers)


def rotate(q, x, y):
    if q == 1:
        return -y, x
    if q == 2:
        return -x, -y
    if q == 3:
        return y, -x
    return x, y


def finish_tree(rows, stream, answers):
    """A changed turn ends the fixed-heading phase. Handle all future changes."""
    size = 1 << (len(rows) - 1).bit_length()
    tree = [(0, 0, 0)] * (2 * size)
    tree[size:size + len(rows)] = rows

    def rebuild(j):
        q, x, y = tree[2 * j]
        t, u, v = tree[2 * j + 1]
        dx, dy = rotate(q, u, v)
        tree[j] = ((q + t) % 4, x + dx, y + dy)

    for j in range(size - 1, 0, -1):
        rebuild(j)
    answers.append(tree[1])
    for i, leg in stream:
        j = size + i
        if tree[j] != leg:
            tree[j] = leg
            while j > 1:
                j //= 2
                rebuild(j)
        answers.append(tree[1])
    return tuple(answers)


def projected(payload):
    """Keep one entry direction per leg until an edit changes a turn."""
    _, initial, edits = payload
    if not edits:
        return ()
    rows = list(initial)
    stream = iter(edits)
    index, first = next(stream)
    rows[index] = first
    directions = bytearray(len(rows))

    def build(lo, hi, q):
        if hi - lo == 1:
            directions[lo] = q
            t, u, v = rows[lo]
            x, y = rotate(q, u, v)
            return (q + t) % 4, x, y
        mid = (lo + hi) // 2
        q, x, y = build(lo, mid, q)
        q, u, v = build(mid, hi, q)
        return q, x + u, y + v

    q, x, y = build(0, len(rows), 0)
    answers = [(q, x, y)]
    for i, leg in stream:
        old = rows[i]
        if leg == old:
            answers.append(answers[-1])
            continue
        rows[i] = leg
        if leg[0] != old[0]:
            return finish_tree(rows, stream, answers)
        dx, dy = rotate(directions[i], leg[1] - old[1], leg[2] - old[2])
        x += dx
        y += dy
        answers.append((q, x, y))
    return tuple(answers)


def exact(result, expected):
    return (type(result) is tuple and len(result) == len(expected)
            and all(type(row) is tuple and len(row) == len(want)
                    and all(type(v) is int for v in row) and row == want
                    for row, want in zip(result, expected)))


def small(run):
    for tag, one in (("text", "."), ("roster", (0,)), ("route", ((3, 7, -5),))):
        run((tag, one, ()))
    for n in (1, 2, 3):
        edits = tuple(product(range(n), "()."))
        for initial in product("().", repeat=n):
            for pair in product(edits, repeat=2):
                run(("text", "".join(initial), pair))

    high = 1 << 167
    for tag, alphabet in (("roster", (0, 1, high, high + 1)),
                          ("route", ((0, -2, 1), (1, 3, 0), (2, 0, -1), (3, 1, 2)))):
        for n in (1, 3):
            for initial in product(alphabet, repeat=n):
                for i, value in product(range(n), alphabet):
                    change = (i, value)
                    run((tag, initial, (change, change, (i, initial[i]))))


def transformations(run):
    # Alternate rough jumps with local reversals, then edit every leaf.
    for n in (5, 7, 8, 9, 15, 16, 17, 31, 33, 65):
        indices = (0, n - 1) * 6 + tuple(range(n)) + tuple(reversed(range(n)))
        text = "".join("()."[i % 3] for i in range(n))
        edits = tuple((i, ".)("[j % 3]) for j, i in enumerate(indices))
        replies = run(("text", text, edits))
        swap = str.maketrans("()", ")(")
        opposite = tuple((n - i - 1, c.translate(swap)) for i, c in edits)
        mirror = run(("text", text[::-1].translate(swap), opposite))
        assert mirror == tuple((b, a) for a, b in replies)

        route = tuple((i % 4, i - 3, 2 - i) for i in range(n))
        edits = tuple((i, ((j // 2) % 4, j - 40, 51 - j)) for j, i in enumerate(indices))
        replies = run(("route", route, edits))
        # Moving then turning may be split into two separate legs.
        split = tuple(leg for t, x, y in route for leg in ((0, x, y), (t, 0, 0)))
        pairs = tuple(change for i, (t, x, y) in edits
                      for change in ((2 * i, (0, x, y)), (2 * i + 1, (t, 0, 0))))
        assert run(("route", split, pairs))[1::2] == replies

    # Lane counts straddle several powers of two in both directions at once.
    for n in (2, 3, 15, 16, 17, 31, 32, 63, 64, 65, 127, 128, 129):
        thresholds = [1 << i for i in range(n.bit_length())]
        rows = tuple(sum((1 << j) | (1 << (167 - j))
                         for j, k in enumerate(thresholds) if row < k - 1)
                     for row in range(n))
        low = (1 << len(thresholds)) - 1
        high = low << (168 - len(thresholds))
        edits = tuple((n - 1, value) for value in (low, high, high, low, 0) * 3)
        edits += ((0, (1 << 168) - 1), (0, rows[0]), (n - 1, 0))
        result = run(("roster", rows, edits))
        reflected = tuple((n - 1 - i, value) for i, value in edits)
        assert run(("roster", rows[::-1], reflected)) == result


def route_limits(run):
    # A single large pair near opposite ends cancels in every reply.
    n, bits = 257, 4096
    u = (1 << (bits - 1)) + 2 * n
    v = (1 << (bits - 1)) + 6 * n
    rows = ((0, u, v),) + ((0, 1, 1),) * (n - 2) + ((0, -u, -v),)
    edits = ((0, rows[0]), (1, (0, 3, -4)), (1, rows[1]), (2, (0, 0, 0)))
    replies = run(("route", rows, edits))
    assert replies[0] == replies[2] == (0, n - 2, n - 2)
    assert max(abs(x).bit_length() for row in replies for x in row) <= 9
    # Count distinct required magnitudes analytically from the suffixes.
    values = {sign * (d - k) for k in range(n - 1) for d in (u, v) for sign in (1, -1)}
    assert len(values) == 4 * (n - 1) and all(abs(z).bit_length() == bits for z in values)
    print("wide suffixes", n - 1, "distinct wide integers", len(values),
          "minimum value bits", len(values) * bits, "direction bytes", n)

    # Displacement changes cannot preserve a containing subtree's endpoint.
    n, m = 256, 129
    rows = tuple((i % 4, 0, 0) for i in range(n))
    indices = tuple(0 if j % 2 == 0 else n - 1 for j in range(m))
    edits = tuple((i, (rows[i][0], j + 1, -j)) for j, i in enumerate(indices))
    run(("route", rows, edits))
    h = (n - 1).bit_length()
    assert n - 1 - h <= n < 2 * (n - 1 - h)
    print("endpoint alternation", "initial entries", n, "cursor extensions", n - 1,
          "tree build joins", n - 1, "tree update joins", (m - 3) * h,
          "projected initial merges", n - 1, "projected corrections", m - 1)
    # Change a turn after a long fixed run. All prior displacements must survive.
    more = ((n // 2, (3, 9, 2)), (0, (1, -1, 1)), (n - 1, rows[-1]))
    run(("route", rows, edits + more + more))

    # Exactly h positions apart, the distance budget never decreases.
    nearby = tuple(0 if j % 2 == 0 else h for j in range(m))
    near = tuple((i, (rows[i][0], j + 1, j)) for j, i in enumerate(nearby))
    run(("route", rows, near))
    print("height separation", h, "directional writes after setup",
          (m - 1) * h + (m - 1) // 2, "projected corrections", m - 1)

    # Visit every row once in a scattered permutation, then undo in reverse.
    order = tuple((129 * j) % n for j in range(n))
    assert len(set(order)) == n
    changes = tuple((i, (rows[i][0], i + 3, 7 - i)) for i in order)
    undo = tuple((i, rows[i]) for i in reversed(order))
    replies = run(("route", rows, changes + undo))
    assert replies[n:] == replies[n - 2::-1] + ((0, 0, 0),)
    charges = [abs(a - b) - h for a, b in zip(order, order[1:4])]
    assert sum(charges[:2]) <= n < sum(charges)
    print("all rows and undo", "replies", len(replies),
          "tree joins after rebuild", (2 * n - 4) * h, "projected corrections", 2 * n - 1)


def main(original, candidate):
    direct = load("trial", original).direct
    improved = load("improved", candidate).improved
    saved = []
    counts = {}

    def run(payload):
        tag = payload[0]
        methods = (direct, improved, projected) if tag == "route" else (direct, improved)
        expected = reference(payload)
        results = tuple(f(payload) for f in methods)
        for f, result in zip(methods, results):
            if not exact(result, expected):
                raise AssertionError(("MISMATCH", f.__name__, payload, expected, result))
        jobs, replies = counts.get(tag, (0, 0))
        counts[tag] = jobs + 1, replies + len(expected)
        saved.append((payload, expected, results))
        return expected

    small(run)
    transformations(run)
    route_limits(run)
    for payload, expected, results in saved:
        for result in results:
            if not exact(result, expected):
                raise AssertionError(("RETAINED MISMATCH", payload, expected, result))
    for tag, (jobs, replies) in sorted(counts.items()):
        print(tag, "jobs", jobs, "replies", replies)
    print("PASS full replies including types, order and retention")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original module and the proposed module in order.")
    main(*sys.argv[1:])
