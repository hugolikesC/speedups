"""Plan kit pickups and tool reservations from workshop desk sheets."""

import random
import re
from operator import mul, sub


_LINE = rb"(?m)^(request|stock|booked) ([A-Z0-9-]+) = ([0-9]+) (?:kits|blanks|min)$"
_AREAS = (
    (b"A", b"PLY", (b"DRILL", b"SANDER", b"SAW")),
    (b"B", b"CORK", (b"DRILL", b"PRESS", b"CUTTER")),
    (b"C", b"CARD", (b"PRESS", b"PUNCH", b"FOLDER")),
    (b"D", b"FELT", (b"PRESS", b"SEW", b"CUTTER")),
)


def label():
    return "Workshop kit requests and tool reservations"


def _frames(rng, desks, turnover):
    frames = []
    for step in range(24):
        if step == 0 or turnover:
            counts = [[rng.choice(options) for _ in codes]
                      for _, codes, _, options in desks]
        else:
            for i in rng.sample(range(len(desks)), rng.randint(1, 3)):
                counts[i][rng.randrange(len(counts[i]))] = rng.choice(desks[i][3])
        pages = []
        for i, (kind, codes, unit, _) in enumerate(desks):
            lines = [b"Workshop sheet %d\n" % (i + 1)]
            lines.extend(b"%s %s = %d %s\n" % (kind, code, value, unit)
                         for code, value in zip(codes, counts[i]))
            pages.append(b"".join(lines))
        frames.append(tuple(pages))
    return tuple(frames)


def inputs(seed):
    rng = random.Random(seed)
    plan, bins, desks = [], [], []
    for aisle, material, tools in _AREAS:
        jobs = []
        for n in range(1, 4):
            shelf = b"%s%d-%s" % (aisle, n, material)
            bins.append(shelf)
            for _ in range(5):
                job = b"K-%03d" % (len(plan) + 1)
                jobs.append(job)
                plan.append((job, shelf, rng.choice(tools),
                             rng.randint(1, 4), rng.randint(3, 10)))
        desks.append((b"request", jobs, b"kits", range(8)))
    desks.append((b"stock", bins, b"blanks", range(16, 65)))
    desks.append((b"booked", sorted({row[2] for row in plan}), b"min", range(0, 91, 5)))
    rng.shuffle(plan)
    setup = (210, tuple(plan))
    return {"local": (setup, _frames(rng, desks, False)),
            "turnover": (setup, _frames(rng, desks, True))}


def direct(payload):
    (window, plan), frames = payload
    find = re.compile(_LINE).findall
    replies = []
    for pages in frames:
        requests, stock, booked = {}, {}, {}
        sheets = {b"request": requests, b"stock": stock, b"booked": booked}
        for page in pages:
            for kind, code, number in find(page):
                sheets[kind][code] = int(number)
        rows = []
        for job, shelf, tool, blanks, minutes in plan:
            want, left, start = requests[job], stock[shelf], booked[tool]
            kits = min(want, left // blanks, (window - start) // minutes)
            pulled = kits * blanks
            end = start + kits * minutes
            stock[shelf], booked[tool] = left - pulled, end
            rows.append((job, shelf, tool, kits, want - kits, pulled, start, end))
        replies.append(tuple(rows))
    return tuple(replies)


def _fit(want, left, start, window, blanks, minutes):
    return min(want, left // blanks, (window - start) // minutes)


def _finish(start, kits, minutes):
    return start + kits * minutes


def integrated(engine, payload):
    (window, plan), frames = payload
    scan = engine.search(_LINE)
    graph = engine.graph()
    pages = iter(frames)
    previous = scan.apply(next(pages))
    sources = {b"request": {}, b"stock": {}, b"booked": {}}
    for sheet in previous:
        for hit in sheet:
            _, kind, code, number = hit.values
            sources[kind][code] = graph.input(int(number))

    # Preserve the input handles. The copies refer to successively later
    # states of each physical bin and tool in this one draft schedule.
    stock = sources[b"stock"].copy()
    booked = sources[b"booked"].copy()
    close = graph.input(window)
    outputs = []
    for job, shelf, tool, blanks, minutes in plan:
        want, left, start = sources[b"request"][job], stock[shelf], booked[tool]
        units, duration = graph.input(blanks), graph.input(minutes)
        kits = graph.call(_fit, want, left, start, close, units, duration)
        pulled = graph.call(mul, kits, units)
        end = graph.call(_finish, start, kits, duration)
        stock[shelf] = graph.call(sub, left, pulled)
        booked[tool] = end
        outputs.extend((kits, graph.call(sub, want, kits), pulled, start, end))
    program = graph.compile(*outputs)
    labels = tuple(zip(*plan))[:3]

    def board(edits):
        # Each row consumes five successive scalar targets in declaration order.
        values = iter(program.apply(edits))
        return tuple(zip(*labels, values, values, values, values, values))

    replies = [board({})]
    for batch in pages:
        current = scan.apply(batch)
        edits = {}
        for i, sheet in enumerate(current):
            old = previous[i] if i < len(previous) else ()
            if sheet == old:
                continue
            for j, hit in enumerate(sheet):
                # An earlier quantity can change width and shift spans.
                # Equal row values still describe exactly the same input.
                if j < len(old) and hit.values == old[j].values:
                    continue
                _, kind, code, number = hit.values
                edits[sources[kind][code]] = int(number)
        replies.append(board(edits))
        previous = current
    return tuple(replies)
