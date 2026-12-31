"""Project deposit credits for repeating reusable bottle orders."""


def _append_plan(nxt, cost, visits, deposit, width, bonus, carry):
    """Each visit owns a contiguous group of states, one per stamp balance."""
    base = len(nxt)
    for i, (returned, issued) in enumerate(visits):
        next_base = base + ((i + 1) % len(visits)) * width
        net = (returned - issued) * deposit
        for balance in range(width):
            stamps = balance + returned
            if stamps >= width:
                nxt.append(next_base + (stamps % width if carry else 0))
                cost.append(net + bonus)
            else:
                nxt.append(next_base + stamps)
                cost.append(net)


def generate(seed, n, m, horizon):
    """Build complete periodic orders and independent preview requests."""
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * bound) >> 64

    nxt, cost, openings = [], [], []
    while len(nxt) < n:
        openings.append(len(nxt))
        remaining = n - len(nxt)
        if remaining >= 12:
            cards = [k for k in (6, 8, 10, 12) if 2 * k <= remaining]
            width = cards[draw(len(cards))]
            length = min((4, 8, 13, 26, 52)[draw(5)], remaining // width)
            bonus = (5, 10, 15, 20)[draw(4)]
            carry = draw(3) != 0
        else:
            # A deposit-only plan has one possible balance at each visit.
            width, length, bonus, carry = 1, remaining, 0, False
        deposit = (10, 20, 25, 50)[draw(4)]
        usual = 2 + draw(3)
        orders = [6 if draw(7) == 0 else usual + draw(2) - draw(2)
                  for _ in range(length)]
        visits = [(orders[i - 1] - int(draw(14) == 0), order)
                  for i, order in enumerate(orders)]
        _append_plan(nxt, cost, visits, deposit, width, bonus, carry)

    queries = []
    lower = horizon // 2
    for i in range(m):
        start = openings[draw(len(openings))] if draw(5) == 0 else draw(n)
        # A draw always advances exactly once, even for a singleton range.
        steps = horizon if i == 0 else lower + draw(horizon - lower + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for pos, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[pos]
            pos = nxt[pos]
        answers.append((pos, total))
    return tuple(answers)
