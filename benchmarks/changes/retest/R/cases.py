"""Two invented, independent scheduling feeds. Each answer is a proposal."""
from random import Random


def first_room(request, read):
    """First suitable room in walking order, empty string if none, None for a blank card."""
    card = read("meeting/" + request)
    if type(card) is not bytes or len(card) != 6:
        return None
    day, start, length, party, needs, entrance = card
    route = read(f"walk/{entrance}")
    if type(route) is not str or not length or start + length > 32:
        return ""
    interval = ((1 << length) - 1) << start
    prefix = f"busy/{day}/"
    for room in route:
        spec = read("room/" + room)
        if type(spec) is not bytes or len(spec) != 2:
            continue
        seats, features = spec
        if seats < party or features & needs != needs:
            continue
        busy = read(prefix + room)
        if busy is None or (type(busy) is int and not busy & interval):
            return room
    return ""


def _rooms(rng):
    rooms = "ABCDEFGHIJ"
    initial = {"walk/0": rooms, "walk/1": rooms[::-1]}
    sizes = (8, 12, 16, 24, 36, 48, 40, 24, 16, 10)
    equipment = (1, 3, 5, 7, 3, 7, 5, 7, 3, 1)
    for room, seats, features in zip(rooms, sizes, equipment):
        initial["room/" + room] = bytes((seats, features))

    def meeting():
        duration = rng.choice((2, 2, 3, 4, 6))
        return bytes((rng.randrange(5), rng.randrange(33 - duration), duration,
                      rng.choice((4, 6, 8, 10, 12, 15, 18, 24, 30, 40)),
                      rng.choice((0, 1, 1, 2, 3, 5, 7)), rng.randrange(2)))

    def reservation():
        length = rng.randint(2, 6)
        return ((1 << length) - 1) << rng.randrange(33 - length)

    # Only occupied room-days appear in the calendar feed. Preserve each
    # reservation separately during generation so a cancellation releases it whole.
    ledger = {f"busy/{day}/{room}": [] for day in range(5) for room in rooms}
    for key, blocks in ledger.items():
        if key in ("busy/0/A", "busy/0/B"):
            continue
        for _ in range(rng.randrange(2, 7)):
            block = reservation()
            if not sum(blocks) & block:
                blocks.append(block)
        initial[key] = sum(blocks)

    board = [f"card-{i}" for i in range(36)]
    for card in board[1:]:
        initial["meeting/" + card] = meeting()
    # A small Monday meeting starts beside entrance 0. Another channel then
    # confirms a booking in A at the same time, leaving B as the next choice.
    initial["meeting/card-0"] = bytes((0, 4, 2, 6, 1, 0))
    ledger["busy/0/A"].append(3 << 4)
    frames = [({}, board.copy()), ({"busy/0/A": 3 << 4}, board.copy())]
    keys = tuple(ledger)
    for _ in range(34):
        if rng.randrange(4) == 0:
            key = "meeting/" + rng.choice(board[1:])
            delta = {key: None if rng.randrange(5) == 0 else meeting()}
        else:
            key = rng.choice(keys)
            blocks = ledger[key]
            block = reservation()
            if blocks and (sum(blocks) & block or rng.randrange(3) == 0):
                blocks.pop(rng.randrange(len(blocks)))
            else:
                blocks.append(block)
            delta = {key: sum(blocks) or None}
        frames.append((delta, board.copy()))
    return "r-seminar-rooms", first_room, initial, frames


def first_slot(request, read):
    """Earliest appointment start. The room also needs one free cleanup tick."""
    visit = read("visit/" + request)
    if type(visit) is not bytes or len(visit) != 5:
        return None
    adviser, room, begin, end, duration = visit
    if not (begin < end <= 48 and 0 < duration <= end - begin):
        return None
    staff = read(f"staff/{adviser}")
    space = read(f"space/{room}")
    if type(staff) is not int or type(space) is not int:
        return None
    together = staff & space & ((1 << end) - (1 << begin))
    starts = together & (space >> duration)
    for offset in range(1, duration):
        starts &= together >> offset
    return (starts & -starts).bit_length() - 1 if starts else None


def _slots(rng):
    # Six advisers and four shared consultation rooms. One bit means free.
    day = (1 << 48) - 1
    free = {f"staff/{i}": day ^ (7 << (20 + i)) for i in range(6)}
    free.update({f"space/{i}": day for i in range(4)})
    holds = []

    def transact():
        # Independent booking channels confirm and release whole appointments.
        # Each pair of masks is disjoint from all previous holds on its resource.
        if holds and (len(holds) >= 24 or rng.random() < 0.44):
            a, b, work, use = holds.pop(rng.randrange(len(holds)))
            free[a] |= work
            free[b] |= use
        else:
            for _ in range(20):
                a = f"staff/{rng.randrange(6)}"
                b = f"space/{rng.randrange(4)}"
                span = rng.randrange(2, 5)
                start = rng.randrange(48 - span)
                work = ((1 << span) - 1) << start
                use = work | (1 << (start + span))
                if free[a] & work == work and free[b] & use == use:
                    free[a] ^= work
                    free[b] ^= use
                    holds.append((a, b, work, use))
                    return {a: free[a], b: free[b]}
            return {}
        return {a: free[a], b: free[b]}

    def visit():
        window = rng.choice((6, 9, 12, 18, 24))
        start = rng.randrange(49 - window)
        return bytes((rng.randrange(6), rng.randrange(4), start, start + window, rng.randrange(2, 5)))

    for _ in range(28):
        transact()
    initial = free.copy()
    queue = [f"ticket-{i}" for i in range(48)]
    for ticket in queue:
        initial["visit/" + ticket] = visit()
    frames = [({}, queue.copy())]
    serial = len(queue)
    for _ in range(43):
        delta = {}
        for _ in range(rng.randrange(2, 5)):
            delta.update(transact())
        for _ in range(rng.randrange(1, 4)):
            delta["visit/" + queue.pop(0)] = None
            ticket = f"ticket-{serial}"
            serial += 1
            queue.append(ticket)
            delta["visit/" + ticket] = visit()
        frames.append((delta, queue.copy()))
    return "r-adviser-slots", first_slot, initial, frames


def cases(seed):
    rng = Random(seed)
    yield _rooms(rng)
    yield _slots(rng)
