"""Materialize ordered three-input computations after each snapshot."""

from random import Random


def label():
    return (
        "Find common one-hour openings for room, staff and equipment",
        "Reprice a product catalogue after discount, tax and price edits",
        "Regenerate localized page paths after navigation edits",
        "Republish a site whose individual page slugs all change",
    )


def _openings(room, staff, equipment):
    free = room & staff & equipment
    return free & (free >> 1)


def _price(cents, discount, tax):
    net = (cents * (10000 - discount) + 5000) // 10000
    return net + (net * tax + 5000) // 10000


def _path(locale, section, page):
    return f"/{locale}/{section}/{page}.html"


def _formula(tag):
    if tag == "openings":
        return _openings
    if tag == "price":
        return _price
    if tag == "path":
        return _path
    raise ValueError(tag)


def _fill(f, rows, state):
    return [f(state[a], state[b], state[c]) for a, b, c in rows]


def direct(payload):
    tag, rows, frames = payload
    f = _formula(tag)
    return tuple(tuple(_fill(f, rows, state)) for state in frames)


def strong(payload):
    """Reuse previous outputs after checking each row's actual operands."""
    tag, rows, frames = payload
    f = _formula(tag)
    out = []
    old = None
    for state in frames:
        if old is None:
            values = _fill(f, rows, state)
        elif old == state:
            out.append(out[-1])
            continue
        else:
            for i, (a, b, c) in enumerate(rows):
                if old[a] != state[a] or old[b] != state[b] or old[c] != state[c]:
                    values[i] = f(state[a], state[b], state[c])
        out.append(tuple(values))
        old = state
    return tuple(out)


def _readers(rows, size):
    users = [set() for _ in range(size)]
    for i, (a, b, c) in enumerate(rows):
        users[a].add(i)
        users[b].add(i)
        users[c].add(i)
    return users


def optimized(payload):
    """Check each shared input once and follow its reverse references."""
    tag, rows, frames = payload
    f = _formula(tag)
    out = []
    old = users = None
    for state in frames:
        if old is None:
            values = _fill(f, rows, state)
        elif old == state:
            out.append(out[-1])
            continue
        else:
            changed = [j for j in range(len(state)) if old[j] != state[j]]
            if 3 * len(changed) >= len(state):
                values = _fill(f, rows, state)
            else:
                if users is None:
                    users = _readers(rows, len(state))
                affected = users[changed[0]]
                if len(changed) > 1:
                    affected = affected.union(*(users[j] for j in changed[1:]))
                if 2 * len(affected) >= len(rows):
                    values = _fill(f, rows, state)
                else:
                    for i in affected:
                        a, b, c = rows[i]
                        values[i] = f(state[a], state[b], state[c])
        out.append(tuple(values))
        old = state
    return tuple(out)


def _calendar(draw):
    # Each staff member can use twelve rooms, with room-specific equipment.
    rows = tuple((r, 12 + s, 28 + (r + 3 * s) % 16)
                 for s in range(16) for r in range(12))
    state = [((1 << (20 + draw(12))) - 1) << draw(17) for _ in range(44)]
    frames = [tuple(state)]
    for t in range(15):
        for _ in range(2 if t % 5 == 4 else 1):
            state[draw(44)] ^= 3 << draw(47)
        frames.append(tuple(state))
    return "openings", rows, tuple(frames)


def _catalogue(draw):
    bands = [20 + draw(8) for _ in range(20)]
    rows = tuple((item, bands[item], 28 + market)
                 for market in range(7) for item in range(20))
    state = ([200 + draw(15000) for _ in bands] +
             [25 * draw(60) for _ in range(8)] +
             [25 * draw(40) for _ in range(7)])
    frames = [tuple(state)]
    for t in range(15):
        if t % 4 == 3:
            state[20 + draw(15)] += 25
        else:
            state[draw(20)] += 1 + draw(90)
        frames.append(tuple(state))
    return "price", rows, tuple(frames)


def _navigation(draw):
    # Each section exposes five topics in four locales.
    offsets = [draw(24) for _ in range(10)]
    rows = tuple((locale, 4 + section, 14 + (offset + j) % 24)
                 for locale in range(4)
                 for section, offset in enumerate(offsets) for j in range(5))
    state = (["en", "de", "fr", "es"] +
             [f"section-{i}" for i in range(10)] +
             [f"topic-{i}" for i in range(24)])
    frames = [tuple(state)]
    for t in range(14):
        for _ in range(1 + (t % 6 == 5)):
            i = 4 + draw(34)
            state[i] = f"guide-{i}-{t}"
        frames.append(tuple(state))
    return "path", rows, tuple(frames)


def _republication(draw):
    rows = tuple((0, 1 + i // 8, 13 + i) for i in range(96))
    header = ("en",) + tuple(f"series-{i}" for i in range(12))
    frames = tuple(header + tuple(f"issue-{t}-{i}-{draw(1000)}" for i in range(96))
                   for t in range(12))
    return "path", rows, frames


def cases(seed):
    random = Random(seed).random

    def draw(limit):
        return int(random() * limit)

    return {
        "first": _calendar(draw),
        "second": _catalogue(draw),
        "third": _navigation(draw),
        "adverse": _republication(draw),
    }
