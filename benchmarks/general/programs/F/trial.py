"""First crossings in changing sequences. All indexes are local to one job."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, chain
from random import Random


_WIDTH = 64
_BLOCK = 32


def _height(line):
    return (max(1, len(line.expandtabs(4))) + _WIDTH - 1) // _WIDTH


def _fragment(i, line, total, target):
    expanded = line.expandtabs(4)
    last = max(0, len(expanded) - 1) // _WIDTH
    part = last - (total - target)
    return i, part, expanded[part * _WIDTH:(part + 1) * _WIDTH]


def _difference(row):
    return row[1] - row[2]


def _receipt(i, event, total, target):
    return i, event[0], total


def _placement(i, host, free, target):
    return i, host[0], free - target


def _spec(kind):
    # Per-row measurement, reply, cumulative mode, strictly positive increments.
    if kind == "wrap":
        return _height, _fragment, True, True
    if kind == "stock":
        return _difference, _receipt, True, False
    if kind == "host":
        return _difference, _placement, False, False
    raise ValueError("unknown application")


def direct(payload):
    kind, initial, events = payload
    rows = list(initial)
    answers = []
    for event in events:
        if type(event) is tuple:
            i, row = event
            rows[i] = row
        elif kind == "wrap":
            part = event - 1
            for i, line in enumerate(rows):
                data = line.expandtabs(4)
                height = max(1, (len(data) + _WIDTH - 1) // _WIDTH)
                if part < height:
                    answers.append((i, part, data[part * _WIDTH:(part + 1) * _WIDTH]))
                    break
                part -= height
            else:
                answers.append(None)
        elif kind == "stock":
            total = 0
            for i, (stamp, received, reserved) in enumerate(rows):
                total += received - reserved
                if total >= event:
                    answers.append((i, stamp, total))
                    break
            else:
                answers.append(None)
        elif kind == "host":
            for i, (name, capacity, used) in enumerate(rows):
                free = capacity - used
                if free >= event:
                    answers.append((i, name, free - event))
                    break
            else:
                answers.append(None)
        else:
            raise ValueError("unknown application")
    return tuple(answers)


def _blocks(rows, events, answers, spec, values=None):
    """Index by block maxima. A replacement dirties only its own block."""
    measure, reply, cumulative, positive = spec
    if values is None:
        values = list(map(measure, rows))
    elif len(values) < len(rows):
        values.extend(map(measure, rows[len(values):]))

    def build(start):
        scores = values[start:start + _BLOCK]
        if cumulative:
            scores = list(accumulate(scores))
        peak = scores[-1] if positive else max(scores)
        return peak, scores[-1] if cumulative else 0, scores

    blocks = [build(i) for i in range(0, len(rows), _BLOCK)]
    for event in events:
        if type(event) is tuple:
            i, row = event
            rows[i] = row
            value = measure(row)
            if values[i] != value:
                values[i] = value
                blocks[i // _BLOCK] = None
            continue

        need = event
        for b, block in enumerate(blocks):
            if block is None:
                blocks[b] = block = build(b * _BLOCK)
            peak, change, scores = block
            if peak >= need:
                if positive:
                    j = bisect_left(scores, need)
                else:
                    for j, score in enumerate(scores):
                        if score >= need:
                            break
                i = b * _BLOCK + j
                answers.append(reply(i, rows[i], event - need + scores[j], event))
                break
            need -= change
        else:
            answers.append(None)
    return tuple(answers)


def strong(payload):
    kind, initial, events = payload
    return _blocks(list(initial), events, [], _spec(kind))


def _repair(i, k, values, end, highs, positions, budget):
    """Charge for gap scans and shifted records. Return None to cut back."""
    value = values[i]
    if k == len(positions) or positions[k] != i:
        if value <= highs[k - 1]:
            return 0  # An earlier row still dominates this one.
    elif value < highs[k]:
        # The next record still beats every possible replacement in this gap.
        stop = positions[k + 1] if k + 1 < len(positions) else end
        cost = stop - i - 1
        tail = len(positions) - k - 1
        if cost + tail > budget:
            return None
        best = highs[k - 1] if k else None
        new_pos, new_highs = [], []
        for j in range(i, stop):
            current = values[j]
            if best is None or current > best:
                best = current
                new_pos.append(j)
                new_highs.append(current)
        positions[k:k + 1], highs[k:k + 1] = new_pos, new_highs
        return cost if len(new_pos) == 1 else cost + tail

    # A new or raised record eliminates just the successors it now dominates.
    stop = bisect_right(highs, value, k)
    moves = 0 if stop == k + 1 else len(positions) - stop
    if moves > budget:
        return None
    positions[k:stop], highs[k:stop] = [i], [value]
    return moves


def optimized(payload):
    """Remember only strict records. Extend as needed and cut back after edits."""
    kind, initial, events = payload
    spec = _spec(kind)
    measure, reply, cumulative, _ = spec
    rows = list(initial)
    n = len(rows)
    budget = n
    end = 0
    values, highs, positions, answers = [], [], [], []
    stream = iter(events)

    for event in stream:
        if type(event) is tuple:
            i, row = event
            # Equal measurements can still change the visible reply.
            rows[i] = row
            if i >= len(values):
                continue
            old = values[i]
            values[i] = measure(row)
            if i >= end or values[i] == old:
                continue
            k = bisect_left(positions, i)
            if not cumulative:
                cost = _repair(i, k, values, end, highs, positions, budget)
                if cost is not None:
                    budget -= cost
                    continue

            del positions[k:]
            del highs[k:]
            end = positions[-1] + 1 if positions else 0
            continue

        k = bisect_left(highs, event)
        if k < len(highs):
            i = positions[k]
            answers.append(reply(i, rows[i], highs[k], event))
            continue
        if end == n:
            answers.append(None)
            continue

        # For a running total, an unfinished prefix ends exactly on a record.
        best = highs[-1] if highs else None
        score = best if highs else 0
        stop = min(n, end + budget)
        known = len(values)
        for i in range(end, stop):
            if i < known:
                value = values[i]
            else:
                value = measure(rows[i])
                values.append(value)
            score = score + value if cumulative else value
            if best is None or score > best:
                best = score
                highs.append(score)
                positions.append(i)
                if score >= event:
                    answers.append(reply(i, rows[i], score, event))
                    budget -= i + 1 - end
                    end = i + 1
                    break
        else:
            if stop < n:
                # Bound cumulative scanning to one source length, including retries.
                del highs, positions
                return _blocks(rows, chain((event,), stream), answers, spec, values)
            budget -= n - end
            end = n
            answers.append(None)
    return tuple(answers)


def label():
    return ("Wrapped text at a scrolling viewport after line edits",
            "Earliest inventory availability after revised receipts and orders",
            "First fitting server as memory use changes across a fleet",
            "Repeated deep inventory queries with corrections near the start")


def cases(seed):
    # Random.random has a reproducible sequence for an integer seed.
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def line(i):
        words = (b"apricot ", b"orange ", b"lemon ", b"plum ", b"lime ")
        return str(i).encode("ascii") + b"\t" + words[pick(5)] * (3 + pick(18))

    doc = tuple(line(i) for i in range(2048))
    edits = []
    for j in range(56):
        if j % 4 == 1:
            i = pick(120)
            edits.append((i, line(i) if j % 12 == 9 else doc[i].upper()))
        if j % 9 == 4:
            i = pick(len(doc))
            edits.append((i, line(i)))
        edits.append(60 + 2 * j + pick(16))

    def entry(i):
        return 5 * i, pick(24), pick(17)

    ledger = tuple(entry(i) for i in range(1536))
    orders = []
    for j in range(36):
        if j % 3 == 1:
            i = pick(len(ledger))
            orders.append((i, entry(i)))
        orders.append(160 + pick(430))

    def host(i):
        capacity = 4096 << (i // 128)
        return "node-" + str(i), capacity, pick(capacity)

    fleet = tuple(host(i) for i in range(512))
    requests = []
    for _ in range(22):
        for _ in range(8):
            i = pick(len(fleet))
            name, capacity, used = fleet[i]
            usage = max(0, min(capacity, used + pick(257) - 128))
            requests.append((i, (name, capacity, usage)))
        requests.append(7200 + pick(12000))

    history = tuple(entry(i) for i in range(320))
    revisions = []
    for j in range(24):
        if j:
            i = pick(12)
            revisions.append((i, entry(i)))
        revisions.append(10000 if j % 3 == 0 else 540 + pick(680))

    return {"first": ("wrap", doc, tuple(edits)),
            "second": ("stock", ledger, tuple(orders)),
            "third": ("host", fleet, tuple(requests)),
            "adverse": ("stock", history, tuple(revisions))}
