"""Online prefix reports with separate regions of dependent work."""

from random import Random


def label():
    return ("Stock levels and missed demand after sales corrections",
            "Renumbered lists in a document after batch edits",
            "Decoded sensor packets after corrections between reset points",
            "Revised first reading in an uninterrupted delta stream")


def _stock(level, change):
    raw = level + change
    level = 0 if raw < 0 else 64 if raw > 64 else raw
    return level, (level, raw - level)


def _number(count, line):
    if line.startswith("* "):
        count += 1
        return count, str(count) + ". " + line[2:]
    return 0, line


def _decode(previous, packet):
    anchor, a, b, c, d = packet
    a += previous if anchor is None else anchor
    b += a
    c += b
    d += c
    return d, (a, b, c, d)


def _scan(kind):
    if kind == "stock":
        return 32, _stock
    if kind == "document":
        return 0, _number
    return 0, _decode


def direct(payload):
    """Rebuild each requested prefix, with the three inner loops inlined."""
    kind, initial, requests = payload
    rows = list(initial)
    answers = []
    for patch, k in requests:
        for index, row in patch:
            rows[index] = row
        out = []
        if kind == "stock":
            level = 32
            for change in rows[:k]:
                raw = level + change
                level = 0 if raw < 0 else 64 if raw > 64 else raw
                out.append((level, raw - level))
        elif kind == "document":
            count = 0
            for line in rows[:k]:
                if line.startswith("* "):
                    count += 1
                    out.append(str(count) + ". " + line[2:])
                else:
                    count = 0
                    out.append(line)
        else:
            last = 0
            for anchor, a, b, c, d in rows[:k]:
                a += last if anchor is None else anchor
                b += a
                c += b
                last = d + c
                out.append((a, b, c, last))
        answers.append(tuple(out))
    return tuple(answers)


def _reports(initial, requests, start, step, sparse):
    rows = list(initial)
    n = len(rows)
    states = [start] + [None] * n
    outputs = [None] * n
    covered = 0
    low, high = n, -1
    pending = 0
    recent = {}
    answers = []

    for patch, k in requests:
        if patch:
            first = covered
            for i, row in patch:
                if rows[i] == row:
                    continue
                rows[i] = row
                if i < covered:
                    if i < first:
                        first = i
                    if sparse:
                        pending |= 1 << i
                    elif i > high:
                        high = i
            if first < covered:
                if not sparse and first < low:
                    low = first
                for size in tuple(recent):
                    if size > first:
                        del recent[size]

        reply = recent.get(k)
        if reply is not None:
            answers.append(reply)
            continue

        limit = min(k, covered)
        if sparse:
            while pending:
                i = (pending & -pending).bit_length() - 1
                if i >= limit:
                    break
                value = states[i]
                while i < limit:
                    value, outputs[i] = step(value, rows[i])
                    i += 1
                    old = states[i]
                    states[i] = value
                    if value == old:
                        break
                # Clear every edit crossed by this run, including its last row.
                pending &= -1 << i
                if i < covered and value != old:
                    # The request stopped before the changed state settled.
                    pending |= 1 << i
                    break
        elif low < limit:
            # One interval, stopping once the final edit has been crossed
            # and the outgoing state agrees with the stored state.
            i = low
            value = states[i]
            while i < limit:
                value, outputs[i] = step(value, rows[i])
                i += 1
                old = states[i]
                states[i] = value
                if i > high and value == old:
                    break
            if i == covered or (i > high and value == old):
                low, high = n, -1
            else:
                low = i
                if high < i:
                    high = i

        if k > covered:
            value = states[covered]
            for i in range(covered, k):
                value, outputs[i] = step(value, rows[i])
                states[i + 1] = value
            covered = k
        reply = tuple(outputs) if k == n else tuple(outputs[:k])
        if len(recent) == 4:
            del recent[next(iter(recent))]
        recent[k] = reply
        answers.append(reply)
    return tuple(answers)


def strong(payload):
    kind, rows, requests = payload
    start, step = _scan(kind)
    return _reports(rows, requests, start, step, False)


def optimized(payload):
    kind, rows, requests = payload
    start, step = _scan(kind)
    return _reports(rows, requests, start, step, True)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    n = 8 * (22 + draw(5))

    def make(kind, continuous=False):
        rows = []
        for i in range(n):
            if kind == "stock":
                row = 64 if i % 10 == 0 else -1 - draw(14)
            elif kind == "document":
                marker = "* " if draw(5) else ""
                row = marker + "Task " + str(draw(10000))
            else:
                anchor = None if continuous or i % 8 else draw(200)
                row = (anchor,) + tuple(draw(13) - 6 for _ in range(4))
            rows.append(row)
        initial = tuple(rows)
        requests = [((), n)]
        sizes = (n // 4, n // 2, 3 * n // 4, n)
        for turn in range(16):
            patch = []
            if continuous:
                positions = [0]
            else:
                positions = []
                for _ in range(3 + draw(3)):
                    i = draw(n)
                    while i in positions or (kind == "stock" and i % 10 == 0):
                        i = draw(n)
                    positions.append(i)
            for i in positions:
                if kind == "stock":
                    row = -1 - draw(14)
                elif kind == "document":
                    marker = "* " if draw(3) else ""
                    row = marker + "Revision " + str(draw(10000))
                else:
                    old = rows[i]
                    row = (old[0], old[1] + 1 + draw(3)) + old[2:]
                patch.append((i, row))
                rows[i] = row
            k = n if continuous else sizes[draw(4)]
            requests.append((tuple(patch), k))
            if not continuous:
                requests.append(((), sizes[draw(3)] if turn % 4 == 0 else n))
                requests.append(((), k))
        return kind, initial, tuple(requests)

    return {"first": make("stock"), "second": make("document"),
            "third": make("sensor"), "adverse": make("sensor", True)}
