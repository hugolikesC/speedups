"""Reuse an immutable result if each replacement preserves its certificate."""

def revise(rows, saved, edits, compute, preserves):
    """Apply an ordered batch and return compute(rows) for the updated list.

    Initially saved == compute(rows). For every valid one-slot substitution,
    preserves(saved, index, old, new) must imply that the answer stays equal.
    Edits are a sized sequence of (index, replacement) pairs.
    """
    pending = iter(edits)
    if 8 * len(edits) <= len(rows):
        for index, new in pending:
            old = rows[index]
            rows[index] = new
            if not preserves(saved, index, old, new):
                break
        else:
            return saved
    # A failed proof ends the checks. Consume the rest and rebuild once.
    for index, new in pending:
        rows[index] = new
    return compute(rows)


def direct(rows, edits, compute):
    for index, new in edits:
        rows[index] = new
    return compute(rows)


# A preview strips inline comments and surrounding whitespace, keeping lines.
def body(line):
    return line.partition(b"#")[0].strip()


def preview(lines):
    return b"\n".join(map(body, lines))


def same_line(answer, index, old, new):
    return body(old) == body(new)


# Report squared distances and slot IDs, in that order for breaking ties.
def nearest(points, *, k):
    from heapq import nsmallest

    return tuple(nsmallest(k, ((x * x + y * y, i) for i, (x, y) in enumerate(points))))


def same_neighbors(answer, index, old, new):
    if not answer:  # A fixed k of zero selects nothing.
        return True
    x, y = old
    a, b = new
    before = x * x + y * y, index
    after = a * a + b * b, index
    cutoff = answer[-1]
    return before == after or (before > cutoff and after > cutoff)


# A dependency edge (u, v, delay) requires ready[v] >= ready[u] + delay.
# Edges are in nondecreasing destination order, with u < v.
def readiness(edges, *, vertices):
    ready = [0] * vertices
    for u, v, delay in edges:
        candidate = ready[u] + delay
        if candidate > ready[v]:
            ready[v] = candidate
    return tuple(ready)


def same_times(ready, index, old, new):
    u, v, delay = old
    a, b, replacement = new
    if u != a or v != b:
        return False
    bound = ready[v] - ready[u]
    return delay == replacement or (delay < bound and replacement <= bound)


class Counts:
    __slots__ = ("builds", "visits", "produced", "probes", "normalized_bytes")

    def __init__(self):
        self.builds = self.visits = self.produced = self.probes = self.normalized_bytes = 0


def replay(initial, batches, compute, preserves):
    """Measure logical operations outside the reusable method. None means direct."""
    rows = list(initial)
    work = Counts()

    def inputs(items):
        for row in items:
            work.visits += 1
            if compute is preview:
                work.normalized_bytes += len(row)
            yield row

    def build(items):
        result = compute(inputs(items))
        work.builds += 1
        work.produced += len(result)
        return result

    def probe(answer, index, old, new):
        work.probes += 1
        if preserves is same_line:
            work.normalized_bytes += len(old) + len(new)
        return preserves(answer, index, old, new)

    answers = [build(rows)]
    for batch in batches:
        if preserves is None:
            result = direct(rows, batch, build)
        else:
            result = revise(rows, answers[-1], batch, build, probe)
        answers.append(result)
    return answers, rows, work


def examples():
    from functools import partial

    lines = tuple(f" item {i:04d} # draft".encode("ascii") for i in range(1024))
    yield "preview", lines, (
        ((7, b"item 0007 # review"), (77, b"\titem 0077  "), (7, b" item 0007 # done")),
    ), preview, same_line

    points = ((2010, 0),) + tuple((i, 0) for i in range(1, 1024))
    closest = partial(nearest, k=5)
    yield "nearest", points, (
        ((762, (5000, -1)), (1, (0, -1)), (8, (5, 0))),
        ((0, (0, 5)), (40, (3000, 0))),
    ), closest, same_neighbors

    edges = tuple(edge for v in range(1, 257) for edge in ((v - 1, v, 10), (0, v, 2 * v)))
    yield "readiness", edges, (
        ((17, (0, 9, 89)), (199, (0, 100, 1)), (509, (0, 255, 2549))),
        ((199, (0, 100, 1000)), (299, (0, 150, 999))),
        ((199, (0, 100, 900)),),
    ), partial(readiness, vertices=257), same_times

    # Controls for startup, failed proofs, the gate and uneven row sizes.
    yield "one-call", points, (), closest, same_neighbors
    short = lines[:64]
    late = tuple((i, short[i] + b"!") for i in range(7)) + ((7, b"visible!"),)
    yield "late-miss", short, (late,), preview, same_line
    dense = tuple((i, short[i] + b"!") for i in range(32))
    yield "dense", short, (dense,), preview, same_line
    yield "equal", short, (((5, b" item 0005 # draft"),),), preview, same_line
    line = b"x" * 16384
    uneven = (line + b" #a",) + (b"v",) * 63
    yield "uneven", uneven, (((0, line + b" #b"),),), preview, same_line


def equal_row(answer, index, old, new):
    return old == new


def main():
    print("Triples give direct / exact-row guard / result guard")
    for name, initial, batches, compute, proof in examples():
        outputs = [replay(initial, batches, compute, g) for g in (None, equal_row, proof)]
        if not outputs[0][:2] == outputs[1][:2] == outputs[2][:2]:
            raise AssertionError(name)
        counts = [record[2] for record in outputs]
        print(f"{name} calls={1 + len(batches)} slots={len(initial)}"
              f" writes={sum(map(len, batches))}", end="")
        fields = ("builds", "visits", "probes", "produced")
        if compute is preview:
            fields += ("normalized_bytes",)
        for field in fields:
            print(" " + field + "=" + "/".join(str(getattr(c, field)) for c in counts), end="")
        print()
    print("PASS  all ordered answers and final inputs match")


if __name__ == "__main__":
    main()
