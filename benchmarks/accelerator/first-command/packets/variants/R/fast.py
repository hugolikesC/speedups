"""Festival estimates for the generated plot, lead, rope and cart layouts."""


def solve(jobs):
    answers = []
    path = None
    for kind, _, data in jobs:
        if kind == "sum":
            prices = data["quotes"]
            total = 0
            for key, w, h, edge in data["plots"]:
                _, area, trim, fee = prices[key]
                total += w * h * area + edge * trim + fee
            answers.append(total)
        elif kind == "ranges":
            n = data["n"]
            extra = (n - 1) * (2 * data["depth"] + data["frontage"])
            answers.append(n * (n + 1) * (3 * data["lead"] + extra) // 6)
        elif kind == "step":
            initial, schedule, ticks = data
            if not ticks:
                answers.append(initial)
                continue
            x, y, width, rope = initial
            pairs, tail = divmod(ticks, len(schedule))
            first = schedule[0]
            turn = 1 if first[1][4] else 2
            rises = 2 * pairs + (tail >= turn)
            rows = 2 * pairs + (tail != 0) + (tail > turn)
            # Each span is its one-based row number times the original width.
            drift = (rows + 1) // 2 if rows & 1 else -(rows // 2)
            climb = rises * schedule[-1][1][4]
            answers.append((x + first[0][2] * width * drift, y + climb,
                            (rises + 1) * width, rope + climb + width * rows * (rows + 1) // 2))
        else:
            nxt, cost, queries = data
            size = len(nxt)
            if len(queries) == 1 and queries[0][1] <= 2 * size:
                v, steps = queries[0]
                total = 0
                for _ in range(steps):
                    total += cost[v]
                    v = nxt[v]
                answers.append(((v, total),))
                continue

            # Only the fresh inverse map can address the reused workspace.
            if path is None:
                path = [0] * 40
                prefix = [0] * 40
            position = [-1] * size
            end = elapsed = 0
            v = queries[0][0]
            while (base := position[v]) < 0:
                position[v] = end
                path[end] = v
                prefix[end] = elapsed
                elapsed += cost[v]
                v = nxt[v]
                end += 1
            period = end - base
            lap = elapsed - prefix[base]
            trips = []
            for v, steps in queries:
                total = 0
                while (start := position[v]) < 0 and steps:
                    total += cost[v]
                    v = nxt[v]
                    steps -= 1
                if steps:
                    stop = start + steps
                    if stop >= end:
                        loops, offset = divmod(stop - base, period)
                        stop = base + offset
                        total += loops * lap
                    total += prefix[stop] - prefix[start]
                    v = path[stop]
                trips.append((v, total))
            answers.append(tuple(trips))
    return tuple(answers)
