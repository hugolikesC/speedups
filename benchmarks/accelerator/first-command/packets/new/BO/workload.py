"""Small planning jobs for a workshop assembling stepped shelving."""


SUM = "sum(item[1] * part[1] * part[2] for item in orders for part in fittings if part[0] == item[0])"
RANGES = "sum(copies * (span + col * gain + 2 * (depth - tier * taper)) for col in range(n) for tier in range(col + 1))"


def generate(seed, count):
    if not 0 <= count <= 128:
        raise ValueError("invalid job count")
    state = (seed * 104729 + 7919) % 2147483646 + 1

    def draw(bound):
        nonlocal state
        state = state * 16807 % 2147483647
        return state * bound // 2147483647

    jobs = []
    for plan in range((count + 3) // 4):
        line_count = 1 + draw(18)
        bin_count = 1 + draw(18)
        models = min(line_count, bin_count, 1 + draw(5))
        quantity = [0] * models
        orders, fittings = [], []
        for line in range(line_count):
            model = line if line < models else draw(models)
            units = 2 + draw(11)
            quantity[model] += units
            # Model, unit count, work order number and due shift.
            orders.append((model, units, 100 * plan + line + 1, 1 + draw(10)))
        for location in range(bin_count):
            model = location if location < models else draw(models)
            pieces = (2, 4, 6, 8, 12, 16, 24)[draw(7)]
            cents = 4 + draw(30) if pieces >= 12 else 35 + draw(320)
            fittings.append((model, pieces, cents, location + 1))
        hardware = {"orders": tuple(orders), "fittings": tuple(fittings)}

        # The lead order needs edge tape on each front and both sides.
        copies = orders[0][1]
        shelves = {
            "n": 1 + draw(8) if draw(5) else draw(19),
            "copies": copies,
            "span": 300 + 5 * draw(61),
            "gain": 5 * (1 + draw(4)),
            "depth": 330 + 5 * draw(31),
            "taper": 5 * (1 + draw(2)),
        }

        # A shift moves each station's waiting kits together or holds
        # them for tooling work. The last field is net finished stock.
        d = 2 + draw(4)
        waiting = tuple(draw(copies + 3) for _ in range(d - 1))
        initial = waiting + (draw(2 * copies + 1) - copies,)
        shifts = []
        for shift in range(1 + draw(4)):
            rows = [[0] * (d + 1) for _ in range(d)]
            for station in range(d - 1):
                advance = shift == 0 or draw(5) != 0
                rows[station + int(advance)][station] = 1
            rows[-1][d - 1] = 1
            rows[0][-1] = copies - 2 + draw(5)
            rows[-1][-1] = -(copies - 2 + draw(5))
            shifts.append(tuple(tuple(row) for row in rows))
        production = (initial, tuple(shifts), draw(121))

        # Stop zero is the kitting bench. The main trolley loop visits
        # one bin per fitting. Inbound aisles merge into that loop.
        circuit = bin_count + 1
        nxt = list(range(1, circuit)) + [0]
        costs = [30 + copies * 2 + draw(30)]
        for model, pieces, _, _ in fittings:
            packs = (pieces * quantity[model] + 7) // 8
            costs.append(6 + draw(13) + 2 * packs)
        for aisle in range(draw(22)):
            nxt.append(len(nxt) - 1 if aisle and draw(3) else draw(circuit))
            costs.append(5 + draw(28))
        requests = [(0, circuit)]
        for _ in range(draw(16)):
            requests.append((draw(len(nxt)), draw(201)))
        trolley = (tuple(nxt), tuple(costs), tuple(requests))

        # Randomize within one complete plan before starting the next.
        block = [
            ("sum", SUM, hardware),
            ("ranges", RANGES, shelves),
            ("step", "", production),
            ("walk", "", trolley),
        ]
        for i in range(3, 0, -1):
            j = draw(i + 1)
            block[i], block[j] = block[j], block[i]
        jobs.extend(block)
    return tuple(jobs[:count])


def direct(kind, source, data):
    if kind == "sum":
        orders, fittings = data["orders"], data["fittings"]
        return sum(
            item[1] * part[1] * part[2]
            for item in orders
            for part in fittings
            if part[0] == item[0]
        )
    if kind == "ranges":
        n, copies = data["n"], data["copies"]
        span, gain = data["span"], data["gain"]
        depth, taper = data["depth"], data["taper"]
        return sum(
            copies * (span + col * gain + 2 * (depth - tier * taper))
            for col in range(n)
            for tier in range(col + 1)
        )
    if kind == "step":
        current, schedule, ticks = data
        for tick in range(ticks):
            following = []
            for row in schedule[tick % len(schedule)]:
                value = row[-1]
                for j, old in enumerate(current):
                    value += row[j] * old
                following.append(value)
            current = tuple(following)
        return current
    if kind == "walk":
        nxt, costs, requests = data
        answers = []
        for start, ticks in requests:
            x, elapsed = start, 0
            for _ in range(ticks):
                elapsed += costs[x]
                x = nxt[x]
            answers.append((x, elapsed))
        return tuple(answers)
    raise ValueError("unknown job")
