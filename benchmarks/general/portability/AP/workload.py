"""Locate the first outstanding unit on each equipment rental receipt."""

from random import Random


_READY = 0
_OUT = 1
_INSPECTION = 2
_SERIAL_BASE = 100_000


def project(row):
    """Only units still out on hire carry a searchable receipt code."""
    return row[1] * _SERIAL_BASE + row[2] if row[3] == _OUT else 0


def special(rows, requests):
    """Build a fresh directory of open rentals, preserving inventory order."""
    first = {}
    for i, row in enumerate(rows):
        if row[3] == _OUT:
            first.setdefault(row[1] * _SERIAL_BASE + row[2], i)
    if 0 in requests:
        # Zero is a valid lookup of the first unit without an open rental.
        for i, row in enumerate(rows):
            if row[3] != _OUT:
                first[0] = i
                break
    return tuple(first.get(code, -1) for code in requests)


def _mixed(items, draw):
    result = list(items)
    for i in range(len(result) - 1, 0, -1):
        j = draw(i + 1)
        result[i], result[j] = result[j], result[i]
    return result


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    inventory = []
    open_slips, unit_slips, closed_slips = [], [], []
    series = 20_000 + draw(50_000)
    for depot in range(10, 15):
        latest = series + draw(10)
        recent = _mixed(range(latest - 23, latest + 1), draw)
        units = []
        for serial in recent[:6]:
            # One return slip per outstanding unit of a multi-piece kit.
            slip = depot, serial
            open_slips.append(slip)
            count = 2 + draw(3)
            unit_slips.extend([slip] * count)
            units.extend([(depot, serial, _OUT)] * count)
            if draw(2):
                units.append((depot, serial, _INSPECTION))

        for serial in recent[6:]:
            closed_slips.append((depot, serial))
            for _ in range(1 + draw(4)):
                state = _INSPECTION if draw(4) == 0 else _READY
                units.append((depot, serial, state))

        # Idle equipment retains its last agreement for the service desk.
        serial = latest - 24
        while len(units) < 300:
            count = min(300 - len(units), 1 + draw(4))
            units.extend([(depot, serial, _READY)] * count)
            serial -= 1
        inventory.extend(units)

    # Assign the units to positions in an asset register independent of issue order.
    rows = tuple((tag, *unit) for tag, unit in
                 enumerate(_mixed(inventory, draw), start=100_000))

    def scans(slips):
        return tuple(depot * _SERIAL_BASE + serial
                     for depot, serial in _mixed(slips, draw))

    desk = _mixed(unit_slips, draw)[:54] + _mixed(closed_slips, draw)[:6]
    audit = _mixed(closed_slips, draw)[:54] + _mixed(open_slips, draw)[:6]
    return {'ordinary': (rows, scans(desk)), 'adverse': (rows, scans(audit))}
