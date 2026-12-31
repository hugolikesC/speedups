"""Daily staffing plans for a science museum."""

SHOWS = "sum(show[1] * role[1] * (show[2] + show[3] + role[2] + role[3]) for show in shows for role in roles if role[0] == show[0])"
TOURS = "sum(prep + (last - first + 1) * briefing + (last - first) * transfer for last in range(n) for first in range(last + 1))"


def _shuffle(items, draw):
    for i in range(len(items) - 1, 0, -1):
        j = draw(i + 1)
        items[i], items[j] = items[j], items[i]


def _shows(galleries, draw, opening):
    types = 2 + draw(min(6, galleries) - 1)
    shows, roles = [], []
    for hall in range(galleries):
        code = hall if hall < types else draw(types)
        # Program, repeat count, demonstration minutes, reset minutes.
        slot = opening if hall == 0 else draw(35)
        shows.append((code, 1 + draw(5), 10 + 5 * (slot // 7), 2 + slot % 7))
    for code in range(types):
        for _ in range(1 + draw(3)):
            # Program, people, preparation minutes, handover minutes.
            roles.append((code, 1 + draw(3), draw(9), draw(6)))
    _shuffle(roles, draw)
    return "sum", SHOWS, {"shows": tuple(shows), "roles": tuple(roles)}


def _tours(galleries, draw, profile):
    return "ranges", TOURS, {
        "n": galleries,
        "prep": 2 + profile % 9,
        "briefing": 3 + profile // 9,
        "transfer": 1 + draw(5),
    }


def _rotation(galleries, draw, ticks):
    posts = 2 + draw(3)
    teams = [1] * posts
    for _ in range(galleries):
        teams[draw(posts)] += 1
    state = tuple(teams) + (-draw(31),)
    phases = []
    for _ in range(1 + draw(4)):
        shift = 1 + draw(posts - 1)
        rows = []
        for dest in range(posts):
            origin = (dest - shift) % posts
            rows.append(tuple(int(j == origin) for j in range(posts)) + (0, 0))
        contact = tuple(1 + draw(5) for _ in range(posts))
        target = 2 * sum(teams) + draw(2 * sum(teams) + 1)
        rows.append(contact + (1, -target))
        phases.append(tuple(rows))
    return "step", "", (state, tuple(phases), ticks)


def _relief(galleries, draw, first_length):
    size = galleries + 1 + draw(galleries)
    order = list(range(size))
    _shuffle(order, draw)
    nxt, cost = [0] * size, [0] * size
    for i, station in enumerate(order):
        if i < galleries:
            nxt[station] = order[(i + 1) % galleries]
            cost[station] = 1 + draw(4)
        else:
            # An entrance briefing leads to a gallery on the relief round.
            nxt[station] = order[draw(galleries)]
            cost[station] = 3 + draw(5)
    queries = tuple((draw(size), first_length if i == 0 else draw(201))
                    for i in range(1 + draw(16)))
    return "walk", "", (tuple(nxt), tuple(cost), queries)


def generate(seed, count):
    state = seed & ((1 << 64) - 1)

    def draw(limit):
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
        return (state * limit) >> 64

    # Sample a defining choice for each report without replacement.
    # Even the smallest pool has enough options for all 32 plans.
    tasks = [(_shows, list(range(35))), (_tours, list(range(72))),
             (_rotation, list(range(121))), (_relief, list(range(201)))]
    jobs = []
    while len(jobs) < count:
        galleries = 3 + draw(10)
        _shuffle(tasks, draw)
        for task, options in tasks:
            choice = options.pop(draw(len(options)))
            jobs.append(task(galleries, draw, choice))
            if len(jobs) == count:
                break
    return tuple(jobs)


def direct(kind, source, data):
    if kind == "sum":
        shows, roles = data["shows"], data["roles"]
        return sum(show[1] * role[1] * (show[2] + show[3] + role[2] + role[3])
                   for show in shows for role in roles if role[0] == show[0])
    if kind == "ranges":
        n, prep = data["n"], data["prep"]
        briefing, transfer = data["briefing"], data["transfer"]
        return sum(prep + (last - first + 1) * briefing + (last - first) * transfer
                   for last in range(n) for first in range(last + 1))
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            old = state + (1,)
            state = tuple(sum(a * b for a, b in zip(row, old))
                          for row in schedule[tick % len(schedule)])
        return state
    if kind == "walk":
        nxt, cost, queries = data
        answers = []
        for station, ticks in queries:
            total = 0
            for _ in range(ticks):
                total += cost[station]
                station = nxt[station]
            answers.append((station, total))
        return tuple(answers)
    raise ValueError(kind)
