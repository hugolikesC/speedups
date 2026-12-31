"""A mixed planning run for ice rink reservations."""

INVOICES = (
    "sum(group[1] * plan[1] + group[2] * plan[2] - group[3] * plan[3] "
    "for group in bookings for plan in tariffs if plan[0] == group[0])"
)
QUOTES = (
    "sum((last - first + 1) * ice + (guided - first + 1) * coach "
    "for last in range(n) for guided in range(last + 1) for first in range(guided + 1))"
)


def _invoices(draw):
    plans = draw(1, 7)
    tariffs = tuple((code, draw(650, 2100), draw(150, 700), draw(50, 400))
                    for code in range(1, plans + 1))
    bookings = []
    for _ in range(draw(1, 18)):
        skaters = draw(1, 30)
        bookings.append((draw(1, plans), skaters, draw(0, skaters), draw(0, skaters)))
    return "sum", INVOICES, {"bookings": tuple(bookings), "tariffs": tariffs}


def _quotes(draw):
    return "ranges", QUOTES, {"n": draw(0, 18), "ice": draw(1800, 7500),
                              "coach": draw(800, 2600)}


def _sessions(draw):
    # Reservations for the next one to three sessions, then cumulative
    # admissions and unused places. New bookings enter after check-in.
    lead = draw(1, 3)
    state = tuple(draw(1, 20) for _ in range(lead)) + (0, 0)
    schedule = []
    for _ in range(draw(1, 4)):
        capacity = draw(80, 180)
        walkins = draw(0, 15)
        shift = []
        for i in range(lead):
            carry = tuple(int(j == i + 1) for j in range(lead))
            shift.append(carry + (0, 0, draw(1, 20)))
        zeros = (0,) * (lead - 1)
        admissions = (1,) + zeros + (1, 0, walkins)
        vacant = (-1,) + zeros + (0, 1, capacity - walkins)
        schedule.append(tuple(shift) + (admissions, vacant))
    return "step", "", (state, tuple(schedule), draw(0, 120))


def _changes(draw):
    # Regular sessions rotate. Extra sessions feed into earlier alternatives.
    size = draw(2, 40)
    regular = draw(2, size)
    nxt = tuple((i + 1) % regular if i < regular else draw(0, i - 1)
                for i in range(size))
    prices = tuple(draw(650, 2100) for _ in range(size))
    fee = draw(25, 175)
    costs = tuple(prices[dest] - prices[i] + fee for i, dest in enumerate(nxt))
    queries = tuple((draw(0, size - 1), draw(0, 200)) for _ in range(draw(1, 16)))
    return "walk", "", (nxt, costs, queries)


def generate(seed, count):
    """Use a local integer sequence so batches reproduce across interpreters."""
    mask = (1 << 64) - 1
    word = seed & mask

    def draw(low, high):
        nonlocal word
        word = (word * 6364136223846793005 + 1442695040888963407) & mask
        return low + ((word * (high - low + 1)) >> 64)

    jobs = []
    while len(jobs) < count:
        group = [_invoices, _quotes, _sessions, _changes]
        while group and len(jobs) < count:
            build = group.pop(draw(0, len(group) - 1))
            jobs.append(build(draw))
    return tuple(jobs)


def direct(kind, source, data):
    if kind == "sum":
        bookings = data["bookings"]
        tariffs = data["tariffs"]
        return sum(group[1] * plan[1] + group[2] * plan[2] - group[3] * plan[3]
                   for group in bookings for plan in tariffs if plan[0] == group[0])
    if kind == "ranges":
        n = data["n"]
        ice = data["ice"]
        coach = data["coach"]
        return sum((last - first + 1) * ice + (guided - first + 1) * coach
                   for last in range(n) for guided in range(last + 1) for first in range(guided + 1))
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            updated = []
            for row in schedule[tick % len(schedule)]:
                value = row[-1]
                for i, field in enumerate(state):
                    value += field * row[i]
                updated.append(value)
            state = tuple(updated)
        return state
    if kind == "walk":
        nxt, costs, queries = data
        replies = []
        for start, ticks in queries:
            position = start
            total = 0
            for _ in range(ticks):
                total += costs[position]
                position = nxt[position]
            replies.append((position, total))
        return tuple(replies)
    raise ValueError("unknown job kind")
