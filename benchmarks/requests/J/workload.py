"""Two editable catalogues. A quote is an integer number of cents or None."""
from random import Random


def _sampler(seed):
    # Use only Random.random's reproducible sequence for bounded draws.
    unit = Random(seed).random
    span = 1 << 53

    def draw(low, high):
        width = high - low + 1
        limit = span - span % width
        while True:
            bits = int(unit() * span)
            if bits < limit:
                return low + bits % width

    return draw


def _catering(q, read, ask):
    if q < 96:  # Each offer has a list price, an optional local price and stock.
        pos = 3 * q
        if not read(pos + 2):
            return None
        local = read(pos + 1)
        return read(pos) if local is None else local
    if q < 144:  # A backup needs approval and is only used on a stockout.
        item = q - 96
        price = ask(item)
        if price is None and read(288 + item):
            return ask(48 + item)
        return price
    if q < 192:  # Three menus pair each main with different sides and drinks.
        menu, main = divmod(q - 144, 16)
        food = ask(96 + main)
        if food is None:
            return None
        side = ask(112 + (main + 3 * menu) % 16)
        if side is None:
            return None
        drink = ask(128 + (main + 5 * menu) % 16)
        return None if drink is None else food + side + drink

    # An advertised price applies only when both meals are available.
    party = q - 192
    large, first = divmod(party, 48)
    a = ask(144 + first)
    if a is None:
        return None
    b = ask(144 + (first + (5 if large else 1)) % 48)
    if b is None:
        return None
    special = read(336 + party)
    if special is not None:
        return special
    return (3 * a + 2 * b) * (10 if large else 4)


def _venue(draw):
    data = []
    for offer in range(96):
        low, high = ((500, 900), (120, 280), (80, 180))[(offer % 48) // 16]
        stocked = 1 if offer < 48 or draw(1, 10) > 1 else 0
        data.extend((draw(low, high), None, stocked))
    data.extend(draw(0, 1) for _ in range(48))
    data.extend([None] * 96)
    initial, frames = tuple(data), []

    def refresh(edits, requests):
        for key, value in edits.items():
            data[key] = value
        frames.append((edits, tuple(requests)))

    # A venue revises one featured item while sales desks browse the menu.
    for _ in range(14):
        item = draw(0, 47)
        pos = 3 * item
        backup = pos + 144
        large = draw(0, 1)
        party = 48 * large + item % 16
        page = tuple(range(192 + 48 * large, 240 + 48 * large))
        featured = 192 + party
        refresh({}, range(192, 288))
        refresh({pos + 1: data[pos] - draw(5, 40)}, page + (featured, 96 + item))
        refresh({backup: data[backup] + draw(-4, 6)}, (*page[:16], featured, item))
        refresh({pos + 2: 0}, reversed(page))
        permission = 288 + item
        refresh({permission: 1 - data[permission]}, (*range(144, 192), item, item + 48))
        special = (50 if large else 20) * draw(760, 925)
        refresh({336 + party: special}, page + (featured,))
        # Restock and update the list under the local override. Overnight
        # expiry has no reader until the next opening.
        refresh({pos + 2: 1, pos: data[pos] + draw(-3, 8)}, page)
        refresh({pos + 1: None, 336 + party: None}, ())
    return initial, 288, _catering, frames


def _buyer(line):
    # The three grades share a customer's order size and assembly policy.
    return 32 * (line // 96) + line % 32


def _dispatch(q, read, ask):
    if q < 96:  # Cheapest available trade price across three vendors.
        best = None
        for vendor in range(3):
            price = read(3 * q + vendor)
            if price is not None:
                net = (price * (10_000 - read(288 + vendor)) + 5000) // 10_000
                if best is None or net < best:
                    best = net
        return best
    if q < 192:  # Assemble a pack in one of three protection grades.
        grade, size = divmod(q - 96, 32)
        carton = ask(size)
        if carton is None:
            return None
        liner = ask(32 + size)
        if liner is None:
            return None
        seal = ask(64 + size)
        if seal is None:
            return None
        return carton + (grade + 1) * liner + (2 if grade == 2 else 1) * seal + 35
    if q < 384:  # Some customers require factory packs.
        line = q - 192
        kit = line % 96
        factory = read(291 + kit)
        if not read(451 + _buyer(line)):
            return factory
        local = ask(96 + kit)
        if factory is None:
            return local
        return factory if local is None else min(factory, local)

    line = q - 384
    price = ask(192 + line)
    if price is None:
        return None
    quantity = read(387 + _buyer(line))
    total = quantity * price
    if quantity >= 100:
        total = (total * 95 + 50) // 100
    if line >= 96 and 0 < total < 30_000:
        total += 1250
    return total


def _wholesale(draw):
    # Synthetic cost anchors keep successive price sheets comparable.
    anchors = ([draw(65, 95) + 3 * s for s in range(32)]
               + [draw(15, 35) + s for s in range(32)]
               + [draw(8, 18) + s // 3 for s in range(32)])

    def offer(item):
        return None if draw(1, 6) == 1 else anchors[item] + draw(-6, 6)

    def pack(kit):
        if draw(1, 5) == 1:
            return None
        grade, size = divmod(kit, 32)
        base = anchors[size] + (grade + 1) * anchors[32 + size]
        return base + (2 if grade == 2 else 1) * anchors[64 + size] + draw(10, 50)

    data = [offer(i) for i in range(96) for _ in range(3)]
    data.extend(draw(0, 800) for _ in range(3))
    data.extend(pack(i) for i in range(96))
    data.extend(draw(15, 180) for _ in range(64))
    data.extend(1 if draw(1, 4) > 1 else 0 for _ in range(64))
    frames = []
    for day in range(90):
        # Two desks, one for pickup and one for delivery, each quote three
        # grades on the day's list of carton sizes. Sample without replacement.
        sizes = list(range(32))
        active = draw(12, 16)
        for i in range(active):
            j = draw(i, 31)
            sizes[i], sizes[j] = sizes[j], sizes[i]
        enquiries = [(desk, s) for s in sizes[:active] for desk in range(2)]
        edits = {}
        if day:
            vendors = (day % 3, (day + 1) % 3)
            edits = {3 * i + v: offer(i) for i in range(96) for v in vendors}
            edits.update({291 + i: pack(i) for i in range(96)})
            if day % 5 == 0:
                edits.update({288 + v: draw(0, 800) for v in range(3)})
            for desk, size in enquiries:
                buyer = 32 * desk + size
                edits[387 + buyer] = draw(15, 180)
                edits[451 + buyer] = 1 if draw(1, 4) > 1 else 0
        requests = tuple(384 + 96 * desk + 32 * grade + size
                         for desk, size in enquiries for grade in range(3))
        frames.append((edits, requests))
    return tuple(data), 576, _dispatch, frames


def cases(seed: int) -> dict[str, tuple]:
    return {
        "j-catering-board": _venue(_sampler(2 * seed)),
        "j-dispatch-packs": _wholesale(_sampler(2 * seed + 1)),
    }
