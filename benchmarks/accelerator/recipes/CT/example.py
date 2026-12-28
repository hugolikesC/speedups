"""Prioritize shelf labels, hold requests and room setups at a public library."""

from random import Random


def label():
    return "Library work board - latest starts"


def _key(ticket):
    # Locations and ticket numbers identify work but do not affect its duration.
    return ticket[2:]


def _priority(ticket):
    _, _, kind, due, units, extra = ticket
    if kind == "labels":
        minutes = 3 + 2 * ((units + 11) // 12) + (units + 3) // 4 + 4 * extra
    elif kind == "holds":
        minutes = 2 + units + 3 * ((units + 7) // 8) + 5 * extra
    else:
        minutes = 5 + 2 * ((units + 5) // 6) + 7 * extra
    return minutes - due


def _display(order, tickets, priorities):
    return tuple((i, tickets[i][0], tickets[i][1], tickets[i][2], -priorities[i])
                 for i in order)


def direct(payload):
    (initial, k), frames = payload
    tickets = list(initial)
    priorities = list(map(_priority, initial))
    positions = range(len(initial))
    order = None
    replies = []
    for batch in frames:
        changed = False
        for i, ticket in batch:
            tickets[i] = ticket
            value = _priority(ticket)
            if priorities[i] != value:
                priorities[i] = value
                changed = True
        if changed or order is None:
            order = sorted(positions, key=priorities.__getitem__, reverse=True)[:k]
        replies.append(_display(order, tickets, priorities))
    return tuple(replies)


def integrated(engine, payload):
    (initial, k), frames = payload
    project = engine.map(_priority, key=_key)
    scores = project.apply(initial)
    ranking = engine.rank(scores, k)
    tickets = list(initial)
    priorities = list(scores)
    replies = []
    for batch in frames:
        updates = []
        if batch:
            values = project.apply(tuple(ticket for _, ticket in batch))
            for (i, ticket), value in zip(batch, values):
                tickets[i] = ticket
                if priorities[i] != value:
                    priorities[i] = value
                    updates.append((i, value))
        order = ranking.apply(tuple(updates))
        replies.append(_display(order, tickets, priorities))
    return tuple(replies)


def inputs(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def choose(values):
        return values[draw(len(values))]

    def place(kind):
        if kind == "labels":
            return "Bay %03d" % (1 + draw(280))
        if kind == "holds":
            return "Desk %02d" % (1 + draw(8))
        return "Room %02d" % (1 + draw(32))

    def request(number, turnover):
        kind = choose(("holds", "holds", "holds", "labels", "labels", "room"))
        if kind == "holds":
            units = 1 + draw(18 if turnover else 6)
            due = 540 + 90 * draw(7)
        elif kind == "labels":
            units = 1 + draw(72) if turnover else choose((6, 12, 18, 24, 36))
            due = choose((540, 720, 960))
        else:
            units = 4 + draw(61) if turnover else choose((6, 12, 18, 24, 36))
            due = 540 + 30 * draw(19)
        if turnover:
            due = 540 + 5 * draw(109)
        return number, place(kind), kind, due, units, draw(4) == 0

    def board(turnover):
        size = 320
        initial = tuple(request(i + 1, turnover) for i in range(size))
        current = list(initial)
        serial = size
        frames = [()]
        for step in range(1, 16 if turnover else 24):
            if not turnover and step % 7 == 0:
                frames.append(())
                continue
            count = 160 + draw(81) if turnover else 12 + draw(9)
            slots = list(range(size))
            batch = []
            for j in range(count):
                p = j + draw(size - j)
                slots[j], slots[p] = slots[p], slots[j]
                i = slots[j]
                number, _, kind, due, units, extra = current[i]
                action = 0 if turnover else draw(4)
                if action < 2:
                    serial += 1
                    ticket = request(serial, turnover)
                elif action == 2:
                    ticket = (number, place(kind), kind, due, units, extra)
                else:
                    moved = due + 30 if due < 1080 else due - 30
                    ticket = (number, current[i][1], kind, moved, units, extra)
                current[i] = ticket
                batch.append((i, ticket))
            frames.append(tuple(batch))
        return (initial, 12), tuple(frames)

    return {"local": board(False), "turnover": board(True)}
