"""Shortlist material requests for the next community workshop session."""

from random import Random


_WINDOWS = (b"0", b"00", b"000")


def label():
    return "Community workshop material picks and tool bookings"


def inputs(seed):
    rng = Random(seed)

    def calendar():
        return bytes(rng.choice(b"01") for _ in range(8))

    aisles = (1,) * 10
    bins = tuple((aisle, rng.randrange(16)) for _ in range(48)
                 for aisle in rng.sample(range(len(aisles)), 2))
    bookings = tuple(calendar() for _ in range(16))
    tickets = tuple((rng.randrange(48), rng.randint(1, 12), rng.randrange(16),
                     rng.randint(1, 3), rng.choice((0, 0, 0, 0, 1, 1, 2)))
                    for _ in range(384))
    setup = (16, aisles, bins, bookings, tickets)

    # A rolling stocktake, with one aisle closed partway through.
    local = []
    counts = [n for _, n in bins]
    roster = list(bookings)
    aisle = rng.randrange(len(aisles))
    for step in range(10):
        access = ((aisle, int(step == 6)),) if step in (3, 6) else ()
        stock = []
        for i in rng.sample(range(len(bins)), 2):
            counts[i] = max(0, counts[i] + rng.choice((-2, -1, 1, 2)))
            stock.append((i, counts[i]))
        tool = rng.randrange(len(roster))
        slot = rng.randrange(8)
        day = roster[tool]
        bit = b"0" if day[slot:slot + 1] == b"1" else b"1"
        roster[tool] = day[:slot] + bit + day[slot + 1:]
        local.append((access, tuple(stock), ((tool, roster[tool]),)))

    # New session plans arrive alongside larger inventory recounts.
    turnover = []
    for _ in range(10):
        blocked = rng.sample(range(len(aisles)), 2)
        access = tuple((i, int(i not in blocked)) for i in range(len(aisles)))
        stock = tuple((i, rng.randrange(16)) for i in rng.sample(range(len(bins)), 32))
        slots = tuple((i, calendar()) for i in rng.sample(range(len(bookings)), 12))
        turnover.append((access, stock, slots))
    return {"local": (setup, tuple(local)), "turnover": (setup, tuple(turnover))}


def direct(payload):
    (k, aisles, bins, bookings, tickets), frames = payload
    opened, counts, days = list(aisles), [n for _, n in bins], list(bookings)
    # Priority and submission order are fixed. Stop at the kth feasible job.
    buckets = [[], [], []]
    for i, (material, need, tool, blocks, priority) in enumerate(tickets):
        buckets[priority].append((i, 2 * material, need, tool, _WINDOWS[blocks - 1]))
    order = buckets[2] + buckets[1] + buckets[0]
    answers = []
    for edits in frames:
        for table, replacements in zip((opened, counts, days), edits):
            for index, value in replacements:
                table[index] = value
        picks = []
        for i, a, need, tool, window in order:
            b = a + 1
            left = counts[a] if opened[bins[a][0]] else 0
            right = counts[b] if opened[bins[b][0]] else 0
            if left < need and right < need:
                continue
            start = days[tool].find(window)
            if start >= 0:
                source = b if right > left else a
                picks.append((i, bins[source][0], source, tool, start))
                if len(picks) == k:
                    break
        answers.append(tuple(picks))
    return tuple(answers)


def _usable(opened, count):
    return count if opened else 0


def _second(left, right):
    return int(right > left)


def _plan(graph, aisles, bins, bookings):
    gates = tuple(map(graph.input, aisles))
    counts = tuple(graph.input(n) for _, n in bins)
    days = tuple(map(graph.input, bookings))
    windows = tuple(map(graph.input, _WINDOWS))
    usable = [graph.call(_usable, gates[a], count)
              for (a, _), count in zip(bins, counts)]
    quantities, sides = [], []
    for i in range(0, len(bins), 2):
        left, right = usable[i:i + 2]
        quantities.append(graph.call(max, left, right))
        sides.append(graph.call(_second, left, right))
    starts = [graph.call(bytes.find, day, win) for day in days for win in windows]
    return (gates, counts, days), graph.compile(*quantities, *sides, *starts)


def integrated(engine, payload):
    (k, aisles, bins, bookings, tickets), frames = payload
    handles, plan = _plan(engine.graph(), aisles, bins, bookings)
    m = len(bins) // 2
    stock_users = [[] for _ in range(m)]
    slot_users = [[] for _ in range(len(bookings) * len(_WINDOWS))]
    ticket_slots = []
    for i, (material, _, tool, blocks, _) in enumerate(tickets):
        slot = tool * len(_WINDOWS) + blocks - 1
        ticket_slots.append(slot)
        stock_users[material].append(i)
        slot_users[slot].append(i)

    def score(i):
        material, need, _, _, priority = tickets[i]
        return priority if stock[material] >= need and starts[ticket_slots[i]] >= 0 else -1

    previous = None
    answers = []
    for edits in frames:
        patch = {table[i]: value for table, pairs in zip(handles, edits) for i, value in pairs}
        outputs = plan.apply(patch)
        stock, sides, starts = outputs[:m], outputs[m:2 * m], outputs[2 * m:]
        updates = []
        if previous is None:
            scores = [score(i) for i in range(len(tickets))]
            ranking = engine.rank(tuple(scores), k)
        else:
            old_stock, old_starts = previous
            dirty = set()
            for j, units in enumerate(stock):
                if units != old_stock[j]:
                    dirty.update(stock_users[j])
            for j, start in enumerate(starts):
                if (start < 0) != (old_starts[j] < 0):
                    dirty.update(slot_users[j])
            for i in dirty:
                value = score(i)
                if value != scores[i]:
                    scores[i] = value
                    updates.append((i, value))
        previous = stock, starts
        picks = []
        for i in ranking.apply(tuple(updates)):
            if scores[i] < 0:
                break
            material, _, tool, _, _ = tickets[i]
            source = 2 * material + sides[material]
            picks.append((i, bins[source][0], source, tool, starts[ticket_slots[i]]))
        answers.append(tuple(picks))
    return tuple(answers)
