"""Four small reports from each branch of a boat hire business."""

SUM_SOURCE = "sum(order[1] * (rate[1] + order[2] * rate[2]) - order[3] * rate[3] for order in orders for rate in tariffs if rate[0] == order[0])"
RANGES_SOURCE = "sum(fee + hourly * (finish - start + 1) + coach * (lesson - start + 1) for finish in range(n) for lesson in range(finish + 1) for start in range(lesson + 1))"


def _sales(draw):
    code = 1 + draw(9000)
    tariffs = []
    for model in range(code, code + 1 + draw(8)):
        fee = 150 + 50 * draw(14)
        hourly = 700 + 50 * draw(47)
        rebate = 50 * (1 + draw(fee // 50))
        tariffs.append((model, fee, hourly, rebate))
    orders = []
    for _ in range(1 + draw(18)):
        model = code + draw(len(tariffs))
        boats = 1 + draw(6)
        orders.append((model, boats, 1 + draw(8), draw(boats + 1)))
    receipts = {"orders": tuple(orders), "tariffs": tuple(tariffs)}

    # Tomorrow's introductory lesson offers use one of today's models.
    _, fee, hourly, _ = tariffs[draw(len(tariffs))]
    offers = {
        "n": 0 if draw(16) == 0 else 5 + draw(14),
        "fee": fee,
        "hourly": hourly,
        "coach": 1000 + 100 * draw(36),
    }
    return ("sum", SUM_SOURCE, receipts), ("ranges", RANGES_SOURCE, offers)


def _fleet(draw):
    # Field zero is ready stock. Other fields are batches on hire, from
    # the latest departures to the batch due back at the end of this hour.
    d = 2 + draw(4)
    peak = 3 + draw(9)
    fleet = d * peak + draw(9)
    out = tuple(draw(peak + 1) for _ in range(d - 1))
    state = (fleet - sum(out),) + out
    departures = (1 + draw(peak),) + tuple(draw(peak + 1) for _ in range(draw(4)))
    shifts = tuple((0,) * j + (1,) + (0,) * (d - j) for j in range(1, d - 1))
    schedule = []
    for quota in departures:
        ready = (1,) + (0,) * (d - 2) + (1, -quota)
        issued = (0,) * d + (quota,)
        schedule.append((ready, issued) + shifts)
    return "step", "", (state, tuple(schedule), draw(121))


def _shuttle(draw):
    # A trailer van follows a circuit of docks. Additional pickup ramps
    # lead back to the circuit, either directly or through another ramp.
    size = 2 + draw(39)
    circuit = 2 + draw(size - 1)
    nxt = tuple(range(1, circuit)) + (0,) + tuple(draw(i) for i in range(circuit, size))
    cost = tuple(3 + draw(18) for _ in range(size))
    queries = tuple(
        (draw(size), draw(2 * size + 1) if draw(4) else draw(201))
        for _ in range(1 + draw(16))
    )
    return "walk", "", (nxt, cost, queries)


def generate(seed, count):
    """Produce complete depot bundles, truncating only the final bundle."""
    state = 1 + seed % 2147483646

    def draw(limit):
        nonlocal state
        state = 48271 * state % 2147483647
        return state * limit // 2147483647

    jobs = []
    while len(jobs) < count:
        sales, offers = _sales(draw)
        bundle = [sales, offers, _fleet(draw), _shuttle(draw)]
        for i in (3, 2, 1):
            j = draw(i + 1)
            bundle[i], bundle[j] = bundle[j], bundle[i]
        jobs.extend(bundle[:count - len(jobs)])
    return tuple(jobs)


def direct(kind, source, data):
    """Compute one requested report literally in the supplied input order."""
    if kind == "sum":
        orders = data["orders"]
        tariffs = data["tariffs"]
        return sum(
            order[1] * (rate[1] + order[2] * rate[2]) - order[3] * rate[3]
            for order in orders
            for rate in tariffs
            if rate[0] == order[0]
        )
    if kind == "ranges":
        n = data["n"]
        fee = data["fee"]
        hourly = data["hourly"]
        coach = data["coach"]
        return sum(
            fee + hourly * (finish - start + 1) + coach * (lesson - start + 1)
            for finish in range(n)
            for lesson in range(finish + 1)
            for start in range(lesson + 1)
        )
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            updated = []
            for row in schedule[tick % len(schedule)]:
                value = row[-1]
                for i, old in enumerate(state):
                    value += row[i] * old
                updated.append(value)
            state = tuple(updated)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        answers = []
        for dock, ticks in queries:
            elapsed = 0
            for _ in range(ticks):
                elapsed += cost[dock]
                dock = nxt[dock]
            answers.append((dock, elapsed))
        return tuple(answers)
    raise ValueError("unknown depot report")
