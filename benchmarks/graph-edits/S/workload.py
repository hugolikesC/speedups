"""Sparse worker-pool allocation and broad fantasy league scoring workloads."""
from operator import add, sub


def _rng(seed):
    # Private Park-Miller stream with an explicit integer range conversion.
    state = seed % 2147483646 + 1

    def draw(stop):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * stop // 2147483647

    return draw


def _graph(inputs):
    nodes = []

    def node(fn, *parents):
        nodes.append((fn, parents))
        return inputs + len(nodes) - 1

    return nodes, node


def _total(*values):
    return sum(values)


_POOLS = 12
_QUEUES = 8


def _quota(workers):
    return workers // _QUEUES


def _free(workers, *reserved):
    return workers - sum(reserved)


def _assign(requests, reserved, free):
    return min(requests, reserved + free)


def _remaining(free, assigned, reserved):
    return free - (assigned - reserved)


def _dispatch(draw):
    # Each block holds online workers followed by eight ready-job counts.
    state = []
    for _ in range(_POOLS):
        workers = 24 + 4 * draw(9)
        state.append(workers)
        state.extend(draw(workers // 4 + 3) for _ in range(_QUEUES))
    initial = tuple(state)
    nodes, node = _graph(len(state))
    grants, idle, waiting = [], [], []
    for base in range(0, len(state), _QUEUES + 1):
        queues = range(base + 1, base + 1 + _QUEUES)
        quota = node(_quota, base)
        floors = [node(min, q, quota) for q in queues]
        free = node(_free, base, *floors)
        pending = []
        # Every queue keeps its reservation. Priorities govern only the surplus.
        for q, floor in zip(queues, floors):
            assigned = node(_assign, q, floor, free)
            grants.append(assigned)
            free = node(_remaining, free, assigned, floor)
            pending.append(node(sub, q, assigned))
        idle.append(free)
        waiting.append(node(_total, *pending))
    totals = [node(_total, *idle), node(_total, *waiting)]
    targets = tuple(grants + idle + waiting + totals)

    frames = [{}]
    for event in range(1, 97):
        site = draw(_POOLS) * (_QUEUES + 1)
        queue = site + 1 + draw(_QUEUES)
        if event == 41:  # Drain one site for maintenance, then restore it.
            previous = state[site]
            drained = site
            edits = {site: 0}
        elif event == 42:
            edits = {drained: previous}
        elif event % 16 == 0:
            edits = {}
        elif event % 11 == 0:
            edits = {queue: state[queue]}  # Repeated queue notification.
        elif event % 8 == 0:
            delta = 4 if state[site] < 24 or draw(2) else -4
            edits = {site: state[site] + delta}
        elif event % 5 == 0 and state[queue]:
            # Reclassify a batch without changing the total amount of work.
            other = site + 1 + ((queue - site + draw(_QUEUES - 1)) % _QUEUES)
            moved = min(state[queue], 1 + draw(4))
            edits = {queue: state[queue] - moved, other: state[other] + moved}
        else:
            size = 1 + draw(5)
            count = state[queue]
            edits = {queue: count + size if count == 0 or draw(2) else max(0, count - size)}
        frames.append(edits)
        for index, value in edits.items():
            state[index] = value
    return initial, tuple(nodes), targets, frames


_TEAMS = 12
_STATS = 13


def _box(draw, contact, power, strike_rate, short):
    # Synthetic daily totals for the batters and pitchers on one roster.
    at_bats = (14 if short else 28) + draw(15)
    hits = sum(draw(100) < contact for _ in range(at_bats))
    homers = sum(draw(100) < power for _ in range(hits))
    runs = homers + sum(draw(100) < 32 for _ in range(hits - homers))
    rbi = homers + sum(draw(100) < 33 for _ in range(hits))
    steals = sum(draw(100) < 8 for _ in range(hits - homers))

    starts = draw(2 if short else 3)
    relievers = 1 + draw(3)
    outs = 3 * relievers + starts * (14 + draw(9))
    wins = sum(draw(100) < 39 for _ in range(starts))
    saves = sum(draw(100) < 23 for _ in range(relievers))
    strikeouts = sum(draw(100) < strike_rate for _ in range(outs))
    earned = sum(draw(100) < 15 for _ in range(outs))
    allowed = sum(draw(100) < 31 for _ in range(outs))
    walks = sum(draw(100) < 11 for _ in range(outs))
    return (runs, homers, rbi, steals, wins, saves, strikeouts, hits, at_bats,
            earned, allowed, walks, outs)


def _season(draw):
    rosters = [(22 + draw(9), 9 + draw(10), 28 + draw(12)) for _ in range(_TEAMS)]
    totals = [0] * (_TEAMS * _STATS)
    frames = [{}]
    for day in range(70):
        edits = {}
        for team, roster in enumerate(rosters):
            box = _box(draw, *roster, short=day % 7 in (0, 3))
            for index, amount in enumerate(box, team * _STATS):
                if amount:
                    totals[index] += amount
                    edits[index] = totals[index]
        if day == 13:
            initial = tuple(totals)
        elif day > 13:
            frames.append(edits)
    return initial, frames


def _round(n, d):
    # Denominators are strictly positive after the opening fortnight.
    return (2 * n + d) // (2 * d)


def _average(hits, at_bats):
    return _round(1000 * hits, at_bats)


def _era(earned, outs):
    return -_round(2700 * earned, outs)


def _whip(runners, outs):
    return -_round(300 * runners, outs)


def _compare(left, right):
    return (left > right) - (left < right)


def _points(team):
    def doubled(*margins):
        # Earlier opponents occur first and have the opposite orientation.
        return _TEAMS + 1 + sum(margins[team:]) - sum(margins[:team])

    return doubled


def _standings(draw):
    initial, frames = _season(draw)
    nodes, node = _graph(len(initial))
    categories = []
    for base in range(0, len(initial), _STATS):
        avg = node(_average, base + 7, base + 8)
        era = node(_era, base + 9, base + 12)
        runners = node(add, base + 10, base + 11)
        whip = node(_whip, runners, base + 12)
        categories.append((*range(base, base + 7), avg, era, whip))

    scoring = [_points(i) for i in range(_TEAMS)]
    scores = [[] for _ in range(_TEAMS)]
    for column in zip(*categories):
        # A single comparison supplies both teams' results in this category.
        margins = [[] for _ in range(_TEAMS)]
        for i in range(_TEAMS):
            for j in range(i + 1, _TEAMS):
                comparison = node(_compare, column[i], column[j])
                margins[i].append(comparison)
                margins[j].append(comparison)
        for i in range(_TEAMS):
            scores[i].append(node(scoring[i], *margins[i]))
    totals = [node(_total, *row) for row in scores]
    leader = node(max, *totals)
    gaps = [node(sub, leader, total) for total in totals]
    points = [index for row in scores for index in row]
    return initial, tuple(nodes), tuple(points + totals + gaps), frames


def cases(seed: int) -> dict[str, tuple]:
    """Return both streams. Each case owns its inputs, nodes, targets and frames."""
    return {
        "render-queue-allocation": _dispatch(_rng(2 * seed)),
        "rotisserie-standings": _standings(_rng(2 * seed + 1)),
    }
