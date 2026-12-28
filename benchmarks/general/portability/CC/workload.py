"""Route support tickets uploaded by store service desks."""

from random import Random


_RESPONSE_MINUTES = (480, 120, 30)
_DAY = 1440


def compute(row):
    """Return the skill group, work queue, release minute and original deadline."""
    group = 4 * row[4] + row[6]
    deadline = row[2] + _RESPONSE_MINUTES[row[5]]
    received = row[3]
    if received >= deadline:
        return group, 2, received, deadline
    if row[7]:
        # Minutes since the last local opening, including overnight windows.
        elapsed = (received + row[8] - row[9]) % _DAY
        if elapsed < row[10]:
            return group, 1, received, deadline
        opening = received + _DAY - elapsed
        if opening < deadline:
            return group, 1, opening, deadline
    return group, 0, received, deadline


def special(rows, requests):
    """Process a batch directly, using the settings supplied with each ticket."""
    budgets = _RESPONSE_MINUTES
    out = []
    for _, _, opened, received, topic, impact, lang, phone, offset, start, span in rows:
        due = opened + budgets[impact]
        ready = received
        if due <= received:
            queue = 2
        elif not phone:
            queue = 0
        else:
            phase = (received + offset - start) % 1440
            wait = 0 if phase < span else 1440 - phase
            if wait < due - received:
                queue = 1
                ready += wait
            else:
                queue = 0
        out.append((4 * topic + lang, queue, ready, due))
    return tuple(out)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    offsets = (-480, -300, 0, 60, 330, 480, 570, 720)
    shifts = ((480, 600), (540, 480), (840, 480), (1200, 600), (0, 1440))
    devices = []
    for device in range(64):
        lang = draw(4)
        phone = int(draw(5) < 3)
        offset = offsets[draw(len(offsets))]
        start, span = shifts[draw(len(shifts))]
        settings = (lang, phone, offset, start, span)
        devices.append((device, 3 + draw(5), settings))

    def tickets(device, count, settings, base, max_age):
        ages = sorted((draw(max_age + 1) for _ in range(count)), reverse=True)
        batch = []
        for serial, age in enumerate(ages, 1):
            topic = draw(4)
            level = draw(10)
            impact = 0 if level < 6 else 1 if level < 9 else 2
            batch.append((device, serial, base - age, topic, impact, settings))
        return batch

    base = (100 + draw(30)) * _DAY + draw(_DAY)
    ordinary = []
    received = base
    for device, count, settings in devices:
        received += 1 + draw(8)
        for d, seq, opened, topic, impact, profile in tickets(
                device, count, settings, received, 45):
            ordinary.append((d, seq, opened, received, topic, impact) + profile)

    # A reconnect drains one pending ticket per device per round.
    recovery = base + _DAY
    pending = [tickets(d, n, profile, recovery, 360) for d, n, profile in devices]
    adverse = []
    for turn in range(7):
        for batch in pending:
            if turn < len(batch):
                d, seq, opened, topic, impact, profile = batch[turn]
                received = recovery + len(adverse) // 48
                adverse.append((d, seq, opened, received, topic, impact) + profile)

    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
