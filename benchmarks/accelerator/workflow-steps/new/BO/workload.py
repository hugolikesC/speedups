"""Check the token balance and final position on board-game racing tracks."""


def generate(seed, n, m, horizon):
    """Build a catalogue of tracks and scenarios for different starting cards."""
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        # One fixed integer update per selection, including a singleton range.
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * bound) >> 64

    nxt = []
    cost = []
    tracks = []
    prizes = (-4, -2, -1, 0, 0, 0, 1, 1, 2, 3, 5)
    while len(nxt) < n:
        base = len(nxt)
        left = n - base
        # A complete track uses one state per square and next card. Reserve
        # room for a smaller training board when the final deck does not fit.
        if left < 24:
            cards, squares = 1, left
        else:
            maximum = min(7, (left - 8) // 8)
            cards = 2 + draw(maximum - 1)
            if left % cards == 0 and left // cards <= 56:
                squares = left // cards
            else:
                squares = min(16 + draw(41), (left - 8) // cards)
        tracks.append((base, squares, cards))

        cap = max(1, min(6, squares - 1))
        deck = [1 + draw(cap) for _ in range(cards)]
        lap_bonus = 3 + draw(5)
        points = [0] + [prizes[draw(len(prizes))] for _ in range(squares - 1)]
        bridge = list(range(squares))
        gate = 1 + draw(4)
        while gate + 2 < squares:
            bridge[gate] = gate + 2 + draw(min(3, squares - gate - 2))
            gate += 6 + draw(6)

        for phase, move in enumerate(deck):
            next_base = base + ((phase + 1) % cards) * squares
            for square in range(squares):
                landing = square + move
                bonus = 0
                if landing >= squares:
                    landing -= squares
                    bonus = lap_bonus
                target = bridge[landing]
                toll = 1 if target != landing else 0
                nxt.append(next_base + target)
                cost.append(bonus + points[target] - toll)

    # Try the same position and round limit with different first cards.
    # Some scenarios start on the line, others resume partway around a track.
    requests = []
    low = horizon // 2
    while len(requests) < m:
        base, squares, cards = tracks[draw(len(tracks))]
        square = 0 if draw(4) == 0 else draw(squares)
        first = draw(cards)
        steps = horizon if not requests else low + draw(horizon - low + 1)
        for variant in range(min(cards, m - len(requests))):
            phase = (first + variant) % cards
            requests.append((base + phase * squares + square, steps))
    return tuple(nxt), tuple(cost), tuple(requests)


def direct(nxt, cost, queries):
    results = []
    append = results.append
    for state, turns in queries:
        balance = 0
        for _ in range(turns):
            balance += cost[state]
            state = nxt[state]
        append((state, balance))
    return tuple(results)
