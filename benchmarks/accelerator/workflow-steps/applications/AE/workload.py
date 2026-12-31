"""Replay a merchant marker on synthetic tabletop harbor boards."""


def generate(seed, n, m, horizon):
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(count):
        # One fixed-width draw even when count is one.
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * count) >> 64

    markings = (0, 0, 0, 0, 0, 1, 2, 3, -1, -2, -4)
    cost = [markings[draw(len(markings))] for _ in range(n)]
    nxt = list(range(1, n + 1))
    docks = []
    board = 0
    while board < n:
        size = 32 + draw(49)
        if n - board < size + 12:
            size = n - board
        end = board + size

        # A market and a final lock anchor the circular main channel.
        length = size if size < 4 else size // 2 + draw(size // 4 + 1)
        quay = board + length
        nxt[quay - 1] = board
        docks.append(board)
        cost[board] = 3 + draw(4)
        if length > 1:
            cost[quay - 1] = -1 - draw(4)

        # Each approach canal enters an existing channel on this board.
        while quay < end:
            docks.append(quay)
            stop = min(end, quay + 2 + draw(7))
            nxt[stop - 1] = board + draw(quay - board)
            quay = stop
        board = end

    # Most trials leave from a dock. Others resume a marker mid-route.
    starts = [docks[draw(len(docks))] if draw(5) < 3 else draw(n)
              for _ in range(m)]
    low = horizon // 2
    queries = tuple((start, horizon if i == 0 else low + draw(horizon - low + 1))
                    for i, start in enumerate(starts))
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    answers = []
    for tile, bells in queries:
        coins = 0
        for _ in range(bells):
            coins += cost[tile]
            tile = nxt[tile]
        answers.append((tile, coins))
    return tuple(answers)
