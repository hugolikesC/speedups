"""Warehouse planning waves with scratch storage local to one call."""


def _patrol(data):
    state, moves, ticks = data
    if not ticks:
        return state
    x, y, u, v, distance = state
    cycles, tail = divmod(ticks, len(moves))
    # Capture the prefix pose while measuring one complete pass.
    dx = dy = length = px = py = partial = 0
    pu, pv = u, v
    for i, move in enumerate(moves, 1):
        step = move[0][2]
        dx += u * step
        dy += v * step
        length += step
        c, s = move[2][2], move[3][2]
        u, v = c*u - s*v, s*u + c*v
        if i == tail:
            px, py, pu, pv, partial = dx, dy, u, v, length
            if not cycles:
                break

    # Prepending a pass rotates the prefix and adds the pass displacement.
    # The generator excludes zero net rotation, so four passes close.
    turns = cycles & 3
    if turns:
        sine = state[2]*v - state[3]*u
        if sine:
            for _ in range(turns):
                px, py = dx - sine*py, dy + sine*px
                pu, pv = -sine*pv, sine*pu
        elif turns & 1:
            px, py, pu, pv = dx - px, dy - py, -pu, -pv
    return x + px, y + py, pu, pv, distance + cycles*length + partial


def _walk(data):
    nxt, cost, queries = data
    ring = nxt.index(0) + 1
    lap = sum(cost[:ring])
    answers = []
    for node, ticks in queries:
        elapsed = 0
        while node >= ring and ticks:
            elapsed += cost[node]
            node = nxt[node]
            ticks -= 1
        if ticks:
            laps, stop = divmod(node + ticks, ring)
            elapsed += laps * lap
            # A signed interval replaces two prefix lookups on a short ring.
            if stop > node:
                elapsed += sum(cost[node:stop])
            elif stop < node:
                elapsed -= sum(cost[stop:node])
            node = stop
        answers.append((node, elapsed))
    return tuple(answers)


def solve(jobs):
    answers = []
    base = None
    for kind, _, data in jobs:
        if kind == "sum":
            if base is None:
                base, full, bare = [0]*6, [0]*6, [0]*6
            # Every used route occurs in ascending order before any repeats.
            fresh = 0
            for route, travel, loaded, empty in data["legs"]:
                if route == fresh:
                    base[route], full[route], bare[route] = travel, loaded, empty
                    fresh += 1
                else:
                    base[route] += travel
                    full[route] += loaded
                    bare[route] += empty
            total = 0
            for route, trips, loaded, empty in data["loads"]:
                total += trips * (base[route] + loaded*full[route] + empty*bare[route])
            answers.append(total)
        elif kind == "ranges":
            n = data["n"]
            triples = n*(n-1)*(n-2)//6
            gaps = triples*(n+1)//4
            answers.append(triples*data["handle"] + gaps*(data["empty"] + data["loaded"]))
        elif kind == "step":
            answers.append(_patrol(data))
        else:
            answers.append(_walk(data))
    return tuple(answers)
