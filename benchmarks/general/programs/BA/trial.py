"""Share exact checks across an ordered family of conjunctive filters."""

from bisect import bisect_left
from random import Random


def label():
    return ("Route shift reports to saved phrase searches",
            "Find buildable product kits for each warehouse inventory",
            "Screen workshop itineraries against appointment times",
            "Check kit availability with almost every bin stocked")


def _contains(report, phrase):
    return phrase in report


def _enough(stock, part):
    return stock[part[0]] >= part[1]


def _open(times, window):
    i = bisect_left(times, window[0])
    return i == len(times) or times[i] >= window[1]


def _test(kind):
    if kind == "search":
        return _contains
    if kind == "kits":
        return _enough
    if kind == "calendar":
        return _open
    raise ValueError(kind)


def direct(payload):
    """Short circuit each rule in the supplied order."""
    kind, checks, rules, records = payload
    test = _test(kind)
    rows = []
    for record in records:
        answer = bytearray(len(rules))
        for u, rule in enumerate(rules):
            for i in rule:
                if not test(record, checks[i]):
                    break
            else:
                answer[u] = 1
        rows.append(bytes(answer))
    return tuple(rows)


def strong(payload):
    """Evaluate each used condition once, then use C-level set disjointness."""
    kind, checks, rules, records = payload
    profiles = [frozenset(rule) for rule in rules]
    used = set().union(*profiles)
    plan = [(i, checks[i]) for i in used]
    all_pass = b"\x01" * len(rules)
    rows = []
    for record in records:
        if kind == "search":
            failed = {i for i, phrase in plan if phrase not in record}
        elif kind == "kits":
            failed = {i for i, (part, minimum) in plan if record[part] < minimum}
        elif kind == "calendar":
            failed = {i for i, window in plan if not _open(record, window)}
        else:
            raise ValueError(kind)
        if failed:
            rows.append(bytes(map(failed.isdisjoint, profiles)))
        else:
            rows.append(all_pass)
    return tuple(rows)


def _batch(test, checks, rules, records):
    width = len(rules)
    # One low bit per byte makes the live mask directly serializable.
    masks = [0] * len(checks)
    for u, rule in enumerate(rules):
        bit = 1 << (8 * u)
        for i in rule:
            masks[i] |= bit
    order = [(mask, checks[i]) for i, mask in enumerate(masks) if mask]
    order.sort(key=lambda pair: pair[0].bit_count(), reverse=True)
    all_pass = b"\x01" * width
    initial = int.from_bytes(all_pass, "little")
    rows = []
    for record in records:
        live = initial
        front = 0
        for i, (mask, condition) in enumerate(order):
            affected = live & mask
            if affected and not test(record, condition):
                live ^= affected
                # Swap only with an already visited position. No unseen test moves.
                if front != i:
                    order[front], order[i] = order[i], order[front]
                front += 1
                if not live:
                    break
        rows.append(all_pass if live == initial else live.to_bytes(width, "little"))
    return tuple(rows)


def optimized(payload):
    """Evaluate only conditions with surviving users. Retest recent vetoes first."""
    kind, checks, rules, records = payload
    if len(records) < 3 or len(rules) < 4:
        return direct(payload)
    return _batch(_test(kind), checks, rules, records)


def _reports(pick):
    bays = tuple(("bay %02d:" % i).encode("ascii") for i in range(8))
    events = (b"low oil", b"coolant leak", b"stop requested", b"high wind",
              b"door open", b"belt slip", b"motor hot", b"part delayed",
              b"tool change", b"feed jam", b"sensor fault", b"reset due",
              b"cleaning", b"call operator", b"load complete", b"test run")
    shifts = (b"day shift", b"night shift", b"relief shift")
    checks = bays + events + shifts
    rules = []
    for i in range(8):
        rules.append((i,))
        rules.append((i, 24 + pick(3)))
        for j in range(6):
            event = 8 + (2 * i + j) % 16
            rules.append((i, event) if j < 4 else (i, event, 24 + pick(3)))
    records = []
    for _ in range(12):
        bay, shift = bays[pick(8)], shifts[pick(3)]
        for _ in range(5):
            records.append(b"workshop " + bay + b" " + shift + b" / " +
                           events[pick(16)] + b" / " + events[pick(16)])
    return "search", checks, tuple(rules), tuple(records)


def _kits(pick, full):
    # A kit needs a chassis, one assembly and a variable list of small parts.
    checks = tuple((i, 1 if i < 8 else 1 + pick(6)) for i in range(56))
    rules = []
    for u in range(64):
        pieces = tuple(24 + (u + 7 * j) % 32 for j in range(2 + pick(4)))
        rules.append((u % 8, 8 + u % 16) + pieces)
    records = []
    for shipment in range(12):
        first = pick(8)
        for snapshot in range(4):
            if full:
                stock = tuple(6 + pick(25) for _ in checks)
                if shipment % 4 == 0 and snapshot == 0:
                    stock = stock[:first] + (0,) + stock[first + 1:]
            else:
                chassis = tuple(1 + pick(4) if (i - first) % 8 < 2 else 0
                                for i in range(8))
                stock = chassis + tuple(pick(9) for _ in range(48))
            records.append(stock)
    return "kits", checks, tuple(rules), tuple(records)


def _calendar(pick):
    # Time is in minutes of a five-day schedule, with 480 minutes per day.
    # Each itinerary needs one long workshop plus two shorter sessions.
    workshops = tuple((i * 240, i * 240 + 150 + pick(61)) for i in range(8))
    labs = tuple((1920 + i * 30, 1940 + i * 30 + pick(11)) for i in range(16))
    clinics = tuple((i * 60, i * 60 + 15 + pick(31)) for i in range(32))
    rules = []
    for u in range(64):
        clinic_day = ((u % 8) // 2 + 1 + pick(3)) % 4
        rules.append((u % 8, 8 + u % 16, 24 + 8 * clinic_day + pick(8)))
    records = tuple(tuple(sorted(pick(2400) for _ in range(15 + pick(12))))
                    for _ in range(48))
    return "calendar", workshops + labs + clinics, tuple(rules), records


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {"first": _reports(pick), "second": _kits(pick, False),
            "third": _calendar(pick), "adverse": _kits(pick, True)}
