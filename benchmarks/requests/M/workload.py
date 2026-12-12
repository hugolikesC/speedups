"""Live cup results and provisional race finals for two fictional competitions."""

from random import Random


def _draw(rng, limit):
    # Use the seeded random() stream throughout, including for small draws.
    return int(rng.random() * limit)


# 128 entrant labels, then a signed match report (left ID, right ID, margin)
# for each of 127 games. Number games by round, left to right.
def _cup(q, read, ask):
    view, game = divmod(q, 127)
    slot = 128 + 3 * game
    if view == 2:
        winner = ask(game)
        if winner is None:
            return None
        return f"{read(winner)} by {abs(read(slot + 2))}"

    if view == 0:
        margin = read(slot + 2)
        if not margin:
            return None

    # Game 64 takes the winners of 0 and 1, 65 takes 2 and 3, etc.
    left = 2 * game if game < 64 else ask(2 * game - 128)
    if view == 0 and (left is None or read(slot) != left):
        return None
    right = 2 * game + 1 if game < 64 else ask(2 * game - 127)
    if view == 1:
        home = "TBD" if left is None else read(left)
        away = "TBD" if right is None else read(right)
        return f"{home} v {away}"
    if right is None or read(slot + 1) != right:
        return None
    return left if margin > 0 else right


def _cup_season(rng):
    field = list(range(128))
    reports = []
    round_ends = []
    while len(field) > 1:
        advancing = []
        for a, b in zip(field[::2], field[1::2]):
            margin = (1 + _draw(rng, 7)) * (-1 if _draw(rng, 2) else 1)
            reports.append((a, b, margin))
            advancing.append(a if margin > 0 else b)
        field = advancing
        round_ends.append(len(reports) - 1)

    # The feed opens with 16 scores already posted.
    initial = [f"Club {i + 1:03d}" for i in range(128)]
    for row in reports[:16]:
        initial.extend(row)
    initial.extend([None] * (3 * (127 - 16)))

    frames = []
    for game in range(16, 127):
        edits = {128 + 3 * game + j: v for j, v in enumerate(reports[game])}
        # A rolling section, the last sixteen bracket, and a small ticker.
        section = range(max(0, game - 23), min(127, game + 9))
        cards = (*section, *range(112, 127))
        queries = tuple(base + g for g in cards for base in (127, 254))
        queries += (game, 126, 254 + game)
        frames.append((edits, queries))

        if game >= 64 and game in round_ends:
            # An earlier score is disputed. Its replacement arrives between
            # polls, then the original report is confirmed after review.
            prior = game
            while prior >= 64:
                prior = 2 * (prior - 64) + _draw(rng, 2)
            slot = 128 + 3 * prior + 2
            margin = reports[prior][2]
            frames.extend([({slot: -margin}, ()), ({}, queries), ({slot: margin}, queries)])
    return tuple(initial), 381, _cup, frames


# 96 runners. Four input columns hold form, attempts one and two, penalty.
# Each qualifying heat and the complete seed list fit in a row of byte IDs.
def _race(q, read, ask):
    if q < 96:
        penalty = read(288 + q)
        if penalty is None:
            return None
        a, b = read(96 + q), read(192 + q)
        if a is None:
            best = b
        elif b is None:
            best = a
        else:
            best = min(a, b)
        return None if best is None else best + penalty
    if q < 108:
        start = 8 * (q - 96)
        ranked = [(t, i) for i in range(start, start + 8) if (t := ask(i)) is not None]
        return bytes(i for _, i in sorted(ranked)[:2])
    if q == 108:
        qualified = [(ask(i), i) for heat in range(96, 108) for i in ask(heat)]
        return bytes(i for _, i in sorted(qualified))
    if q < 133:
        # Assign global seeds alternately A-B-C and C-B-A.
        final, lane = divmod(q - 109, 8)
        pick = lane * 3 + (2 - final if lane % 2 else final)
        seeds = ask(108)
        return seeds[pick] if pick < len(seeds) else None
    if q < 157:
        runner = ask(q - 24)
        if runner is None:
            return None
        raw = ask(runner) - read(288 + runner)
        return (2 * read(runner) + raw) // 3

    start = 8 * (q - 157)
    contenders = []
    for lane in range(start, start + 8):
        prediction = ask(133 + lane)
        if prediction is not None:
            contenders.append((prediction, ask(109 + lane)))
    return min(contenders)[1] if contenders else None


def _race_season(rng):
    form = [51_000 + 10 * _draw(rng, 401) for _ in range(96)]
    initial = tuple(form + [None] * 192 + [0] * 96)
    previous = initial
    frames = []
    for weekend in range(14):
        if weekend:
            form = [t + 10 * (_draw(rng, 21) - 10) for t in form]
        state = form + [None] * 192 + [0] * 96
        for wave in range(8):
            # Three heats upload together, then cycle back for attempt two.
            attempt, group = divmod(wave, 4)
            start = 24 * group
            for i in range(start, start + 24):
                if rng.random() < 0.95:
                    state[96 * (attempt + 1) + i] = form[i] + 10 * (_draw(rng, 181) - 90)
                ruling = _draw(rng, 40)
                if ruling == 0:
                    state[288 + i] = None
                elif ruling <= 3 and state[288 + i] is not None:
                    state[288 + i] += 500

            edits = {i: v for i, v in enumerate(state) if v != previous[i]}
            previous = tuple(state)
            requests = [*range(start, start + 24), *range(96 + group * 3, 99 + group * 3)]
            # One local-only poll. Other polls add a featured final, or all
            # three lineups at the end of each attempt.
            if wave != 1:
                finals = range(3) if group == 3 else (_draw(rng, 3),)
                requests.append(108)
                for final in finals:
                    requests.append(157 + final)
                    for lane in range(final * 8, final * 8 + 8):
                        requests.extend((109 + lane, 133 + lane))
            frames.append((edits, tuple(requests)))
    return initial, 160, _race, frames


def cases(seed: int):
    rng = Random(seed)
    return {"cup-scoreboard": _cup_season(rng), "meet-seeding": _race_season(rng)}
