"""Online conjunctions over fixed rows with one editable condition per step."""

from functools import reduce
from operator import and_
from random import Random


def label():
    return (
        "Check production schedules against machine downtime",
        "Filter log lines as excluded phrases change",
        "Locate depots within all requested delivery radii",
        "Move delivery boundaries with most depots still eligible",
    )


def _frame(kind, rows, rules):
    answer = bytearray(len(rows))
    if kind == "machines":
        for i, row in enumerate(rows):
            for use, down in zip(row, rules):
                if use & down:
                    break
            else:
                answer[i] = 1
    elif kind == "exclude":
        for i, line in enumerate(rows):
            for phrase in rules:
                if phrase in line:
                    break
            else:
                answer[i] = 1
    else:
        for i, (x, y) in enumerate(rows):
            for a, b, rr in rules:
                dx, dy = x - a, y - b
                if dx * dx + dy * dy > rr:
                    break
            else:
                answer[i] = 1
    return bytes(answer)


def direct(payload):
    """Short circuit each row in declaration order on each revision."""
    kind, rows, initial, edits = payload
    rules = list(initial)
    frames = [_frame(kind, rows, rules)]
    for k, value in edits:
        rules[k] = value
        frames.append(_frame(kind, rows, rules))
    return tuple(frames)


def _column(kind, rows, k, rule):
    if kind == "machines":
        bits = [not (row[k] & rule) for row in rows]
    elif kind == "exclude":
        bits = [rule not in line for line in rows]
    else:
        a, b, rr = rule
        bits = []
        for x, y in rows:
            dx, dy = x - a, y - b
            bits.append(dx * dx + dy * dy <= rr)
    return int.from_bytes(bits, "little")


def strong(payload):
    """Cache exact column masks and intersect whole columns with integer AND."""
    kind, rows, initial, edits = payload
    n = len(rows)
    if not initial:
        return (b"\x01" * n,)
    cache = {}

    def get(k, value):
        key = (k, value) if kind == "machines" else value
        mask = cache.get(key)
        if mask is None:
            mask = _column(kind, rows, k, value)
            cache[key] = mask
        return mask

    masks = [get(k, rule) for k, rule in enumerate(initial)]
    frames = [reduce(and_, masks).to_bytes(n, "little")]
    for k, value in edits:
        masks[k] = get(k, value)
        frames.append(reduce(and_, masks).to_bytes(n, "little"))
    return tuple(frames)


def _conflict(row, k, rule):
    return row[k] & rule


def _found(row, k, rule):
    return rule in row


def _outside(row, k, rule):
    a, b, rr = rule
    dx, dy = row[0] - a, row[1] - b
    return dx * dx + dy * dy > rr


def optimized(payload):
    """Maintain a rejection witness or a proof outside the currently edited rule."""
    kind, rows, initial, edits = payload
    reject = _conflict if kind == "machines" else _found if kind == "exclude" else _outside
    rules = list(initial)
    order = list(range(len(rules)))
    blocked = [[] for _ in rules]
    active = []
    flags = bytearray(len(rows))
    for i, row in enumerate(rows):
        for k in order:
            if reject(row, k, rules[k]):
                blocked[k].append(i)
                break
        else:
            active.append(i)
            flags[i] = 1
        # Dense success leaves little to prune. The sample is charged here.
        if i == 7 and len(active) >= 6:
            return strong(payload)

    frames = [bytes(flags)]
    current = None
    for k, value in edits:
        if current != k:
            if current is not None:
                # Close the old edit run, restoring a complete partition.
                keep = []
                failed = blocked[current]
                for i in active:
                    if flags[i]:
                        keep.append(i)
                    else:
                        failed.append(i)
                active = keep

            # Only this bucket lost its proof. Seek a different witness,
            # favoring conditions that have gone longest without edits.
            order.remove(k)
            for i in blocked[k]:
                row = rows[i]
                for j in order:
                    if reject(row, j, rules[j]):
                        blocked[j].append(i)
                        break
                else:
                    active.append(i)
            blocked[k].clear()
            order.append(k)
            current = k

        rules[k] = value
        for i in active:
            flags[i] = not reject(rows[i], k, value)
        frames.append(bytes(flags))
    return tuple(frames)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def changes(size, make, count, span):
        edits = []
        k = draw(size)
        for t in range(count):
            if t and t % span == 0:
                k = (k + 1 + draw(size - 1)) % size
            edits.append((k, make()))
        return tuple(edits)

    def downtime():
        return (15 << draw(60)) | (15 << draw(60)) | (7 << draw(61))

    machines = tuple(tuple(3 << draw(63) for _ in range(16)) for _ in range(144))
    first = ("machines", machines, tuple(downtime() for _ in range(16)),
             changes(16, downtime, 72, 6))

    words = tuple(b"[%03d]" % i for i in range(144))

    def word():
        return words[draw(len(words))]

    lines = tuple(b" ".join(word() for _ in range(29)) for _ in range(144))
    second = ("exclude", lines, tuple(word() for _ in range(18)),
              changes(18, word, 64, 4))

    def area():
        x, y = draw(1001) - 500, draw(1001) - 500
        radius = 610 + draw(300)
        return x, y, radius * radius

    def depots(spread, span):
        points = tuple((draw(2 * spread + 1) - spread, draw(2 * spread + 1) - spread)
                       for _ in range(144))
        return ("delivery", points, tuple(area() for _ in range(12)),
                changes(12, area, 48, span))

    return {"first": first, "second": second, "third": depots(900, 4),
            "adverse": depots(140, 1)}
