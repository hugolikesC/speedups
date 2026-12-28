"""Triage a workshop's material deliveries before the first cart leaves."""

from bisect import bisect_right
from random import Random


def label():
    return "Workshop material runs before tool bookings"


def inputs(seed):
    rng = Random(seed)
    # Two bins per material. Each kit size can be picked from either bin.
    bins = tuple((rng.randint(1, 40), rng.randint(1, 25),
                  rng.randrange(24), rng.randrange(7)) for _ in range(32))
    kits = tuple((i, i + 1, qty) for i in range(0, len(bins), 2) for qty in (4, 8, 12))
    tools = tuple((rng.randint(1, 40), rng.randint(1, 25)) for _ in range(12))
    bookings = tuple((rng.randrange(len(kits)), tool, start)
                     for tool in range(len(tools)) for start in range(15, 180, 20))
    runs = (5, 20, 35, 50, 65, 80, 105, 120, 135, 150, 165, 180)
    setup = bins, kits, tools, bookings, runs, 8
    tickets = range(len(bookings))

    def stream(turnover):
        board = [] if turnover else rng.sample(tickets, 64)
        frames = []
        for step in range(18):
            if turnover:
                board = rng.sample(tickets, rng.randint(48, 78))
                counts, times = rng.randint(14, 24), rng.randint(36, 60)
            else:
                counts, times = rng.randrange(3), rng.randrange(3)
                if step and step % 5 == 0:
                    active = set(board)
                    outside = [i for i in tickets if i not in active]
                    board[rng.randrange(len(board))] = rng.choice(outside)
            stock = tuple((i, rng.randrange(24), rng.randrange(7))
                          for i in rng.sample(range(len(bins)), counts))
            shifts = tuple((i, bookings[i][2] + rng.randint(-5, 5))
                           for i in rng.sample(tickets, times))
            frames.append((stock, shifts, tuple(board)))
        return setup, tuple(frames)

    return {"local": stream(False), "turnover": stream(True)}


def _minutes(bins, source, tool, qty):
    # Start at the dispatch desk. A special issue from the desk takes 15 minutes.
    if source is None:
        x = y = 0
        wait = 15
    else:
        x, y, _, _ = bins[source]
        wait = 0
    metres = x + y + abs(x - tool[0]) + abs(y - tool[1])
    return wait + (qty + 3) // 4 + (metres + 29) // 30


def _urgency(options):
    if not options:
        return 3
    if options == 1:
        return 2
    return 1 if options <= 3 else 0


def direct(payload):
    (bins, kits, tools, bookings, runs, k), frames = payload
    free = [max(0, stock - held) for _, _, stock, held in bins]
    starts = [start for _, _, start in bookings]
    replies = []
    for counts, shifts, board in frames:
        for i, stock, held in counts:
            free[i] = max(0, stock - held)
        for i, start in shifts:
            starts[i] = start

        # Each band can contribute at most its first k tickets.
        groups = ([], [], [], [])
        for ticket in board:
            kit, tool, _ = bookings[ticket]
            primary, reserve, qty = kits[kit]
            source = primary
            if free[primary] < qty:
                source = reserve if free[reserve] >= qty else None
            latest = starts[ticket] - _minutes(bins, source, tools[tool], qty)
            options = bisect_right(runs, latest)
            level = _urgency(options)
            group = groups[level]
            if len(group) < k:
                last = runs[options - 1] if options else None
                group.append((ticket, source, qty, tool, latest, last, level))
                if level == 3 and len(group) == k:
                    break
        replies.append(tuple((groups[3] + groups[2] + groups[1] + groups[0])[:k]))
    return tuple(replies)


def integrated(engine, payload):
    (bins, kits, tools, bookings, runs, k), frames = payload
    # Input slots hold stock and holds in pairs, followed by start times.
    start_at = 2 * len(bins)
    initial = tuple(v for _, _, stock, held in bins for v in (stock, held))
    initial += tuple(start for _, _, start in bookings)
    # Queries form three layers. A booking asks a kit, which asks one or two bins.
    kit_at = len(bins)
    ticket_at = kit_at + len(kits)

    def compute(q, read, ask):
        if q < kit_at:
            return max(0, read(2 * q) - read(2 * q + 1))
        if q < ticket_at:
            primary, reserve, qty = kits[q - kit_at]
            if ask(primary) >= qty:
                return primary
            return reserve if ask(reserve) >= qty else None
        ticket = q - ticket_at
        kit, tool, _ = bookings[ticket]
        source = ask(kit_at + kit)
        return read(start_at + ticket) - _minutes(bins, source, tools[tool], kits[kit][2])

    queries = engine.queries(initial, ticket_at + len(bookings), compute)
    rank = engine.map(lambda latest: bisect_right(runs, latest)).then(_urgency).top(k)
    replies = []
    for counts, shifts, board in frames:
        changes = {}
        for i, stock, held in counts:
            changes[2 * i] = stock
            changes[2 * i + 1] = held
        for i, start in shifts:
            changes[start_at + i] = start
        deadlines = queries.apply(changes, tuple(ticket_at + i for i in board))
        chosen = rank.apply(deadlines)
        sources = queries.apply({}, tuple(kit_at + bookings[board[i]][0] for i in chosen))

        cards = []
        for i, source in zip(chosen, sources):
            ticket = board[i]
            kit, tool, _ = bookings[ticket]
            latest = deadlines[i]
            options = bisect_right(runs, latest)
            last = runs[options - 1] if options else None
            cards.append((ticket, source, kits[kit][2], tool, latest, last, _urgency(options)))
        replies.append(tuple(cards))
    return tuple(replies)
