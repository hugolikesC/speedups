"""Reservation lengths for independent jobs on a print farm."""

from random import Random


# Sheet limit, preparation seconds, reload seconds, sheets per minute.
# Rates are mono simplex, mono duplex, colour simplex and colour duplex.
_STOCK = (
    (500, 30, 24, (80, 48, 48, 30)),
    (350, 45, 32, (64, 38, 36, 22)),
    (200, 60, 40, (44, 26, 30, 18)),
    (400, 35, 28, (72, 42, 42, 26)),
)


def label():
    return "Printer farm batch reservation minutes"


def _setup(recipe):
    pages = 1 + (recipe & 63)
    stock = (recipe >> 6) & 3
    mode = (recipe >> 8) & 3
    staple = recipe >> 10
    tray, load, reload_time, rates = _STOCK[stock]
    sheets = (pages + 1) // 2 if mode & 1 else pages
    capacity = tray // sheets
    prepare = load + pages * (3 if mode & 2 else 1)
    if staple:
        capacity = min(capacity, 40)
        prepare += 12
    return sheets, rates[mode], prepare, reload_time, capacity, 2 * staple


def score(item):
    """Elapsed seconds including setup, whole-set reloads and finishing."""
    copies = 1 + (item & 1023)
    sheets, rate, prepare, reload_time, capacity, finish = _setup((item >> 10) & 2047)
    running = (60 * sheets * copies + rate - 1) // rate
    stops = (copies - 1) // capacity
    return prepare + running + stops * reload_time + finish * copies


def post(value):
    """Book full five-minute slots and return their length in minutes."""
    return 5 * ((value + 299) // 300)


class _Reservations(dict):
    """A per-call ticket cache backed by quantity-independent plans."""

    __slots__ = ("plans",)

    def __init__(self):
        self.plans = [None] * 2048

    def __missing__(self, item):
        minutes = self.from_plan(item)
        self[item] = minutes
        return minutes

    def from_plan(self, item):
        recipe = (item >> 10) & 2047
        plan = self.plans[recipe]
        if plan is None:
            sheets, rate, prepare, reload_time, capacity, finish = _setup(recipe)
            # Scale everything by rate, then round just once to a whole slot.
            plan = ((prepare + 300) * rate - 1, 60 * sheets + finish * rate,
                    reload_time * rate, capacity, 300 * rate)
            self.plans[recipe] = plan
        base, unit, stop, capacity, divisor = plan
        copies = 1 + (item & 1023)
        work = base + copies * unit + ((copies - 1) // capacity) * stop
        return 5 * (work // divisor)


def special(payload):
    _, frames = payload
    tickets = _Reservations()
    lookup = tickets.__getitem__
    from_plan = tickets.from_plan
    cold = False
    replies = []
    for _, items in frames:
        before = len(tickets)
        if cold and len(items) > 16:
            # The prefix produces real replies and tests whether reuse returned.
            prefix = tuple(map(lookup, items[:16]))
            if len(tickets) - before >= 14:
                replies.append(prefix + tuple(map(from_plan, items[16:])))
                continue
            replies.append(prefix + tuple(map(lookup, items[16:])))
        else:
            replies.append(tuple(map(lookup, items)))
        cold = (len(tickets) - before) * 8 >= 7 * len(items)
    return tuple(replies)


# Service queues for handbills, folded instructions, manuals and catalogues.
# Each offers common page counts, stocks, run sizes, colour and stapling.
_SERVICES = (
    ((1, 2), (1, 2), (25, 50, 100, 200, 250, 500, 1000), 1, 0),
    ((2, 4, 6, 8), (0, 3), (10, 20, 25, 50, 100, 200), 0, 0),
    ((10, 16, 24, 32, 48, 64), (0, 3), (5, 10, 15, 20, 30, 50), 0, 1),
    ((4, 8, 12, 16, 20, 24), (0, 1), (10, 25, 50, 100, 150, 200), 1, 1),
)


def _pick(draw, options):
    return options[int(draw() * len(options))]


def _ticket(copies, pages, stock, duplex, colour, staple):
    return ((copies - 1) | ((pages - 1) << 10) | (stock << 16)
            | (duplex << 18) | (colour << 19) | (staple << 20))


def _standard(draw, service):
    lengths, stocks, quantities, colour, staple = service
    pages = _pick(draw, lengths)
    return _ticket(_pick(draw, quantities), pages, _pick(draw, stocks),
                   int(pages > 1), colour, staple)


def _queues(draw):
    queues = [[_standard(draw, service) for _ in range(148 + int(draw() * 17))]
              for service in _SERVICES]
    frames = []
    for visit in range(8):
        pending = list(range(len(queues)))
        while pending:
            index = pending.pop(int(draw() * len(pending)))
            jobs, service = queues[index], _SERVICES[index]
            if visit:
                # Completed files leave. New files arrive. Some waiting
                # orders are requoted with a revised copy count.
                del jobs[:12 + int(draw() * 9)]
                jobs.extend(_standard(draw, service) for _ in range(12 + int(draw() * 9)))
                for _ in range(6):
                    pos = int(draw() * len(jobs))
                    quantity = 1 + int(draw() * 250)
                    jobs[pos] = (jobs[pos] & ~1023) | (quantity - 1)
            frames.append(((), tuple(jobs)))
    return (), tuple(frames)


def _intake(draw):
    # Separate incoming quote lists have custom quantities and document sizes.
    frames = []
    for _ in range(28):
        jobs = []
        for _ in range(150 + int(draw() * 51)):
            pages = 1 + int(draw() * 64)
            copies = 1 + int(draw() * 600)
            stock = int(draw() * 4)
            duplex = int(pages > 1 and draw() < 0.75)
            colour = int(draw() < 0.5)
            staple = int(pages > 2 and draw() < 0.6)
            jobs.append(_ticket(copies, pages, stock, duplex, colour, staple))
        frames.append(((), tuple(jobs)))
    return (), tuple(frames)


def cases(seed):
    draw = Random(seed).random
    return {"ordinary": _queues(draw), "adverse": _intake(draw)}
