"""Generate move archives and pattern requests for a tabletop league."""

from random import Random

LANES = b"ABCDEFG"


def _record(rng, log, limit, players):
    """Append a game and remember where each lane was claimed."""
    cuts = [len(log)]
    available = list(range(len(LANES)))
    stones = ([0] * len(LANES), [0] * len(LANES))
    previous = [-1, -1]
    claims = [0, 0]
    turn = 0
    while len(log) < limit:
        favorite, persist, contest = players[turn]
        tickets = available.copy()
        for lane, bias in (
            (favorite, 2),
            (previous[turn], persist),
            (previous[1 - turn], contest),
        ):
            if lane in available:
                tickets.extend([lane] * bias)
        lane = rng.choice(tickets)
        log.append(LANES[lane])
        previous[turn] = lane
        stones[turn][lane] += 1
        if stones[turn][lane] == 3:
            available.remove(lane)
            cuts.append(len(log))
            claims[turn] += 1
            if claims[turn] == 4:
                break
        turn = 1 - turn

    if cuts[-1] < len(log):
        cuts.append(len(log))
    return tuple(cuts)


def generate(seed, n, q):
    """Return a byte archive and a tuple of search windows with move sequences."""
    if not 1 <= n <= 131072 or not 0 <= q <= 32768:
        raise ValueError("expected 1 to 131072 bytes and 0 to 32768 requests")

    rng = Random(seed)
    roster = [
        (rng.randrange(len(LANES)), rng.randrange(1, 5), rng.randrange(1, 5))
        for _ in range(12)
    ]
    per_round = len(roster) // 2
    log = bytearray()
    games = []
    while len(log) < n:
        rng.shuffle(roster)
        for seat in range(0, len(roster), 2):
            games.append(_record(rng, log, n, roster[seat:seat + 2]))
            if len(log) < n:
                log.extend(b"\n")
            if len(log) == n:
                break

    data = bytes(log)
    requests = []
    for _ in range(q):
        focus = rng.randrange(len(games))
        game = games[focus]
        source = game if rng.randrange(4) else rng.choice(games)
        if rng.randrange(3) == 0:
            phase = rng.randrange(len(source) - 1)
            word = data[source[phase]:source[phase + 1]]
        else:
            length = min(rng.randrange(1, 6), source[-1] - source[0])
            start = rng.randrange(source[0], source[-1] - length + 1)
            word = data[start:start + length]

        scope = rng.randrange(4)
        if scope == 0:
            left, right = game[0], game[-1]
        elif scope == 1:
            first = focus - focus % per_round
            last = min(first + per_round, len(games)) - 1
            left, right = games[first][0], games[last][-1]
        elif scope == 2:
            left, right = 0, game[0]
        else:
            left, right = 0, n
        requests.append((left, right, word))
    return data, tuple(requests)
