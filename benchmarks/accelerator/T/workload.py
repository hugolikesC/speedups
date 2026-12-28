"""Freight transfer reviews at a two-hall parcel terminal."""

from random import Random


def label():
    return "Freight timetable and platform transfers"


def _slack(gap, src, dst):
    crossing = 4 if (src < 8) != (dst < 8) else 0
    return gap - 6 - 2 * abs(src - dst) - crossing


def score(item, read):
    inbound = str(item >> 5)
    arrival = read("arr" + inbound)
    if arrival < 0:
        return -1
    outbound = str(item & 31)
    gap = read("dep" + outbound) - arrival
    if gap < 6:
        return -1
    return _slack(gap, read("src" + inbound), read("dst" + outbound))


def post(value):
    if value < 0:
        return 0
    if value >= 30:
        return 7
    return 1 + value // 5


def _schedule(rand, disruption):
    # Four banks of arrivals and departures, two hours apart.
    plan = {}
    for i in range(32):
        bank, slot = divmod(i, 8)
        start = 360 + 120 * bank + 6 * slot
        key = str(i)
        plan["arr" + key] = start + rand(7) - 3
        plan["dep" + key] = start + 36 + rand(7) - 3
        plan["src" + key] = rand(16)
        plan["dst" + key] = rand(16)
    fields = tuple(plan)

    def booking(bank):
        # A consignment can use a subset of the departures in its bank.
        inbound = bank * 8 + rand(8)
        options = list(range(bank * 8, bank * 8 + 8))
        if disruption:
            # Recovery desks can also use the following bank. At the last
            # bank they also handle freight stranded from the previous one.
            if bank == 3:
                inbound = 16 + rand(16)
            else:
                options.extend(range(bank * 8 + 8, bank * 8 + 16))
        count = 6 + rand(3)
        departures = sorted(options.pop(rand(len(options))) for _ in range(count))
        return tuple(32 * inbound + d for d in departures)

    def manifest(bank):
        return [booking(bank) for _ in range(20 + rand(7))]

    def bulletin():
        available = list(fields)
        changes = []
        count = 16 + rand(17) if disruption else rand(4)
        for _ in range(count):
            key = available.pop(rand(len(available)))
            if key[:3] in ("src", "dst"):
                revised = rand(16)
            elif disruption:
                revised = -1 if rand(12) == 0 else plan[key] + rand(106)
            else:
                revised = plan[key] + rand(16) - 3
            changes.append((key, revised))
        return tuple(changes)

    lists = {} if disruption else {bank: manifest(bank) for bank in range(4)}
    frames = []
    active, previous = rand(4), None
    for _ in range(36):
        changes = bulletin()
        if disruption:
            jobs = manifest(active)
        else:
            jobs = lists[active]
            if rand(8) == 0:
                jobs[rand(len(jobs))] = booking(active)
        items = tuple(item for job in jobs for item in job)
        frames.append((changes, items))
        if previous is not None and rand(2) == 0:
            active, previous = previous, active
        else:
            active, previous = (active + 1 + rand(3)) % 4, active
    return tuple(plan.items()), tuple(frames)


def cases(seed):
    draw = Random(seed).random

    def rand(limit):
        return int(draw() * limit)

    return {"ordinary": _schedule(rand, False), "adverse": _schedule(rand, True)}


class _View:
    __slots__ = ("through", "support", "answer")

    def __init__(self):
        self.through = 0
        self.support = 0
        self.answer = None


def _assemble(items, cache, arrivals, departures, sources, destinations):
    out = []
    for item in items:
        grade = cache[item]
        if grade is None:
            i = item >> 5
            j = item & 31
            arrival = arrivals[i]
            gap = departures[j] - arrival
            if arrival < 0 or gap < 6:
                grade = 0
            elif gap >= 70:
                # Even the longest transfer takes just 40 minutes.
                grade = 7
            else:
                grade = post(_slack(gap, sources[i], destinations[j]))
            cache[item] = grade
        out.append(grade)
    return tuple(out)


def special(payload):
    initial, frames = payload
    arrivals, departures = [0] * 32, [0] * 32
    sources, destinations = [0] * 32, [0] * 32
    columns = {"arr": arrivals, "dep": departures, "src": sources, "dst": destinations}
    routes = {}
    for key, value in initial:
        index = int(key[3:])
        column = columns[key[:3]]
        column[index] = value
        if key[:3] in ("arr", "src"):
            stripe = slice(index * 32, index * 32 + 32)
            bit = 1 << index
        else:
            stripe = slice(index, None, 32)
            bit = 1 << (32 + index)
        routes[key] = column, index, stripe, bit

    cache = [None] * 1024
    blank = [None] * 32
    journal = []
    views = {}
    replies = []
    for changes, items in frames:
        dirty = 0
        for key, replacement in changes:
            column, index, stripe, bit = routes[key]
            if column[index] != replacement:
                column[index] = replacement
                if not dirty & bit:
                    cache[stripe] = blank
                    dirty |= bit
        journal.append(dirty)

        # Only an actual second request pays for building the support mask.
        view = views.get(items)
        if view is None:
            view = views[items] = _View()
        else:
            if not view.support:
                for item in set(items):
                    view.support |= (1 << (item >> 5)) | (1 << (32 + (item & 31)))
            for update in journal[view.through:]:
                if update & view.support:
                    break
            else:
                view.through = len(journal)
                replies.append(view.answer)
                continue

        view.answer = _assemble(items, cache, arrivals, departures, sources, destinations)
        view.through = len(journal)
        replies.append(view.answer)
    return tuple(replies)
