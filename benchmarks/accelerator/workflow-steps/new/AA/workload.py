"""Replay wagon shunting cards and count wagon-metres handled."""


def generate(seed, n, m, horizon):
    mask = (1 << 64) - 1
    state = (seed + 1) & mask

    def draw(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    def sequence(start, count):
        cards = list(range(start, start + count))
        for i in range(count - 1, 0, -1):
            j = draw(i + 1)
            cards[i], cards[j] = cards[j], cards[i]
        return cards

    nxt = [0] * n
    work = [0] * n
    duty_starts = []
    base = 0
    while base < n:
        end = min(n, base + 14 + draw(49))
        if n - end < 8:
            end = n
        size = end - base
        lead = 120 + 10 * draw(25)
        if size == 1:
            # A single card exchanges equal cuts on the two legs.
            work[base] = 2 * lead * (1 + draw(6))
            duty_starts.append(base)
            break

        # Store pulls and deliveries by siding. The scheduled ordering
        # within each phase comes from that yard's operating plan.
        sidings = max(1, (size - draw(size // 3 + 1)) // 2)
        for slot in range(sidings):
            wagons = 3 + draw(18)
            metres = lead + 15 * wagons + 20 * slot + 5 * draw(21)
            work[base + slot] = work[base + sidings + slot] = wagons * metres
        pulls = sequence(base, sidings)
        deliveries = sequence(base + sidings, sidings)
        roster = pulls + deliveries
        for before, after in zip(roster, roster[1:]):
            nxt[before] = after
        nxt[roster[-1]] = roster[0]

        # Clear any arriving cuts once before the regular roster repeats.
        staging = base + 2 * sidings
        for card in range(staging, end):
            wagons = 2 + draw(23)
            work[card] = wagons * (lead + 15 * wagons + 10 * draw(56))
            nxt[card] = card + 1 if card + 1 < end else roster[0]
        duty_starts.append(staging if staging < end else roster[0])
        base = end

    # Some replays start on a new duty, others at a handover mid-plan.
    starts = [duty_starts[draw(len(duty_starts))] if draw(4) == 0 else draw(n)
              for _ in range(m)]
    low = horizon // 2
    queries = tuple((x, horizon if i == 0 else low + draw(horizon - low + 1))
                    for i, x in enumerate(starts))
    return tuple(nxt), tuple(work), queries


def direct(nxt, cost, queries):
    answers = []
    for card, steps in queries:
        wagon_metres = 0
        for _ in range(steps):
            wagon_metres += cost[card]
            card = nxt[card]
        answers.append((card, wagon_metres))
    return tuple(answers)
