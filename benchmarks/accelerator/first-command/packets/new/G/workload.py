"""Order margins, storage, weekly accounts and press work for a small publisher."""

SUM_SOURCE = (
    "sum(order[1] * (order[2] - book[1] - book[2]) - order[3] - book[3] "
    "for order in orders for book in books if order[0] == book[0])"
)
RANGE_SOURCE = (
    "sum((initial + title * growth - (month - title) * sales) * storage "
    "for month in range(n) for title in range(month + 1))"
)


def _orders(draw):
    first = 1000 + draw(8000)
    # Edition code, printing and royalty per copy, packing per parcel.
    books = tuple((first+i, 180 + draw(390), 45 + draw(126), 20 + draw(81))
                  for i in range(1 + draw(18)))
    orders = []
    for _ in range(1 + draw(18)):
        code = first + draw(len(books))
        copies = (1, 1, 2, 3, 5, 10, 12, 24)[draw(8)]
        price = (650 if copies >= 10 else 1100) + 25 * draw(24)
        postage = 180 + 25 * copies + draw(130)
        orders.append((code, copies, price, postage))
    return {"orders": tuple(orders), "books": books}


def _storage(draw):
    sales = 4 + draw(15)
    return {"n": draw(19), "initial": 18 * sales + draw(180),
            "growth": 5 + draw(26), "sales": sales, "storage": 1 + draw(7)}


def _accounts(draw):
    demand = tuple(4 + draw(16) for _ in range(1 + draw(4)))
    price = 600 + 25 * draw(40)
    printing = 175 + draw(251)
    state = (120 + draw(380), demand[0], price * draw(6), draw(9501) - 1500)
    schedule = []
    for i, quantity in enumerate(demand):
        change = demand[(i+1) % len(demand)] - quantity
        delivered = 0 if draw(5) == 0 else 8 + draw(15)
        packing = 25 + draw(76)
        schedule.append(((1, -1, 0, 0, delivered),
                         (0, 1, 0, 0, change),
                         (0, price, 0, 0, 0),
                         (0, -packing, 1, 1, -printing * delivered)))
    return state, tuple(schedule), draw(121)


def _press(draw):
    # One-off proofs precede the repeating list of reprints. Each title
    # has a changeover, one or more text sections and a finishing task.
    proofs = draw(5)
    cost = [1 + draw(9) for _ in range(proofs)]
    for _ in range(1 + draw(5)):
        cost.append(draw(18) - 5)
        cost.extend(draw(9) - 4 for _ in range(1 + draw(5)))
        cost.append(draw(12) - 5)
    nxt = tuple(range(1, len(cost))) + (proofs,)
    queries = []
    for i in range(1 + draw(16)):
        if not i or draw(3):
            start = draw(len(cost))
        queries.append((start, draw(201)))
    return nxt, tuple(cost), tuple(queries)


def generate(seed, count):
    if not 0 <= count <= 128:
        raise ValueError("unsupported job count")
    state = 1 + (104729 * seed + 17) % 2147483646

    def draw(stop):
        nonlocal state
        state = 16807 * state % 2147483647
        return state * stop // 2147483647

    jobs = []
    while len(jobs) < count:
        block = [("sum", SUM_SOURCE, _orders), ("ranges", RANGE_SOURCE, _storage),
                 ("step", "", _accounts), ("walk", "", _press)]
        while block and len(jobs) < count:
            kind, source, build = block.pop(draw(len(block)))
            jobs.append((kind, source, build(draw)))
    return tuple(jobs)


def direct(kind, source, data):
    if kind == "sum":
        orders, books = data["orders"], data["books"]
        return sum(order[1] * (order[2] - book[1] - book[2]) - order[3] - book[3]
                   for order in orders for book in books if order[0] == book[0])
    if kind == "ranges":
        n, initial, growth = data["n"], data["initial"], data["growth"]
        sales, storage = data["sales"], data["storage"]
        return sum((initial + title * growth - (month - title) * sales) * storage
                   for month in range(n) for title in range(month + 1))
    if kind == "step":
        state, schedule, ticks = data
        stock, demand, due, cash = state
        for week in range(ticks):
            delivery, forecast, invoice, payment = schedule[week % len(schedule)]
            stock, demand, due, cash = (
                stock - demand + delivery[-1],
                demand + forecast[-1],
                invoice[1] * demand,
                cash + due + payment[1] * demand + payment[-1],
            )
        return stock, demand, due, cash
    if kind == "walk":
        nxt, cost, queries = data
        answers = []
        for start, steps in queries:
            pos = start
            delay = 0
            for _ in range(steps):
                delay += cost[pos]
                pos = nxt[pos]
            answers.append((pos, delay))
        return tuple(answers)
    raise ValueError("unknown report")
