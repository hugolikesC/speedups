"""Estimate the next shelving or reservation time for returned library copies."""

from random import Random


_MINUTES = (1, 2, 4, 2)


def label():
    return "City library returns and reservations"


def score(item, read):
    title, home = divmod(item, 4)
    pickup = read(f"hold_{title}")
    branch = pickup - 1 if pickup else home
    trip = read(f"trip_{branch}")
    if trip < 0:
        return -1
    crew = read(f"crew_{branch}")
    if not crew:
        return -1
    lane = 3 if pickup else read(f"shelf_{title}")
    ahead = read(f"ahead_{4 * lane + branch}")
    return trip + (ahead // crew + 1) * _MINUTES[lane]


def post(value):
    """Zero means paused. Bands 1 to 24 cover two hours, 25 means later."""
    if value < 0:
        return 0
    return min(25, (value + 4) // 5)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def scan(size, mixed):
        items = []
        while len(items) < size:
            code = 4 * pick(48) + pick(4)
            copies = 1 if mixed else 1 + pick(3)
            items.extend([code] * min(copies, size - len(items)))
        return items

    def build(busy):
        state = {}
        for title in range(48):
            state[f"hold_{title}"] = 0 if pick(2 if busy else 4) else 1 + pick(4)
            state[f"shelf_{title}"] = pick(3)
        for b in range(4):
            state[f"trip_{b}"] = 3 + pick(32)
            state[f"crew_{b}"] = 1 + pick(4)
        for line in range(16):
            state[f"ahead_{line}"] = pick(70 if busy else 28)
        initial = tuple(state.items())
        trays = [scan(112 + pick(49), busy) for _ in range(3 if busy else 1)]
        frames = []
        for t in range(32):
            changes = {}
            tray = trays[t % len(trays)]
            if t and busy:
                # A different intake desk is in view. Replace a scanned bundle
                # with the next returns before the tray is shown again.
                count = 10 + pick(19)
                del tray[:count]
                tray.extend(scan(count, True))
                titles = list(range(48))
                for _ in range(3 + pick(5)):
                    title = titles.pop(pick(len(titles)))
                    field = f"hold_{title}"
                    changes[field] = (state[field] + 1 + pick(4)) % 5
                for b in range(4):
                    changes[f"trip_{b}"] = 2 + pick(42)
                    line = 4 * pick(4) + b
                    changes[f"ahead_{line}"] = pick(100)
                changes[f"crew_{pick(4)}"] = pick(6)
                changes[f"shelf_{pick(48)}"] = pick(3)
            elif t:
                # One cart stays open across polls. Sometimes a group leaves,
                # another arrives, or the operator changes the display order.
                if t % 7 == 0:
                    del tray[:4 + pick(5)]
                    tray.extend(scan(6 + pick(7), False))
                elif t in (10, 24):
                    tray.sort(key=lambda code: (code % 4, code // 4))
                elif t == 18:
                    tray.sort()
                if t % 6:
                    field = f"ahead_{pick(16)}"
                    changes[field] = max(0, state[field] + pick(7) - 3)
                if t % 3 == 1:
                    field = f"hold_{pick(48)}"
                    changes[field] = 0 if state[field] else 1 + pick(4)
                if t % 5 == 2:
                    changes[f"trip_{pick(4)}"] = 3 + pick(32)
                if t % 8 == 3:
                    field = f"shelf_{pick(48)}"
                    changes[field] = (state[field] + 1) % 3
                if t == 13:
                    changes["crew_1"] = 0
                elif t == 16:
                    changes["crew_1"] = 1 + pick(4)
            state.update(changes)
            frames.append((tuple(changes.items()), tuple(tray)))
        return initial, tuple(frames)

    return {"ordinary": build(False), "adverse": build(True)}


def special(payload):
    """Maintain a map from copy codes to lines and another from lines to bands."""
    initial, frames = payload
    state = dict(initial)
    home = [bytes(range(4 * lane, 4 * lane + 4)) for lane in range(3)]
    held = [bytes([12 + branch]) * 4 for branch in range(4)]
    lines = [tuple(range(b, 16, 4)) for b in range(4)]
    service = [(f"trip_{j % 4}", f"crew_{j % 4}", f"ahead_{j}", _MINUTES[j // 4])
               for j in range(16)]
    routes = bytearray(256)
    bands = bytearray(256)
    answers = []
    previous_items = ()
    previous_bands = b""

    for number, (changes, items) in enumerate(frames):
        if number == 0:
            state.update(changes)
            titles = range(48)
            queues = range(16)
        else:
            titles = []
            queues = []
            for field, value in changes:
                if state[field] == value:
                    continue
                state[field] = value
                name, index = field.split("_")
                index = int(index)
                if name == "hold" or name == "shelf":
                    titles.append(index)
                elif name == "ahead":
                    queues.append(index)
                else:
                    queues.extend(lines[index])

        # Overlapping changes can enqueue a line more than once. Once there
        # are enough visits to cover a whole table, just refresh it in order.
        if len(titles) >= 48:
            titles = range(48)
        if len(queues) >= 16:
            queues = range(16)
        for title in titles:
            pickup = state[f"hold_{title}"]
            block = held[pickup - 1] if pickup else home[state[f"shelf_{title}"]]
            i = 4 * title
            routes[i:i+4] = block
        for line in queues:
            trip_key, crew_key, ahead_key, duration = service[line]
            trip = state[trip_key]
            crew = state[crew_key]
            if trip < 0 or not crew:
                bands[line] = 0
            else:
                bands[line] = post(trip + (state[ahead_key] // crew + 1) * duration)

        if titles or queues:
            lookup = routes.translate(bands)
        if items != previous_items:
            packed = bytes(items)
            previous_items = items
        current = packed.translate(lookup)
        if current != previous_bands:
            reply = tuple(current)
            previous_bands = current
        answers.append(reply)
    return tuple(answers)
