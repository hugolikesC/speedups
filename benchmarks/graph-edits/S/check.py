"""Replay every callback, compare with independent models, and report counts."""
from workload import cases


def require(ok, what):
    if not ok:
        raise AssertionError(what)


def integer(value):
    return type(value) is int and -(1 << 63) <= value < (1 << 63)


def validate(case):
    require(type(case) is tuple and len(case) == 4, "case")
    initial, nodes, targets, frames = case
    require(all(type(x) is tuple for x in (initial, nodes, targets)), "graph containers")
    m, n = len(initial), len(nodes)
    require(10 <= m <= 600 and all(map(integer, initial)), "inputs")
    require(200 <= n <= 3000 and 1 <= len(targets) <= 160, "dimensions")
    require(type(frames) is list and 36 <= len(frames) <= 160 and frames[0] == {}, "frames")
    require(20000 <= n * len(frames) <= 120000, "work bounds")
    for edits in frames:
        require(type(edits) is dict, "edits")
        require(all(type(k) is int and 0 <= k < m and integer(v)
                    for k, v in edits.items()), "replacement")
    depths = [0] * m
    for i, item in enumerate(nodes, m):
        require(type(item) is tuple and len(item) == 2, "node")
        fn, parents = item
        require(callable(fn) and type(parents) is tuple, "callback")
        require(all(type(p) is int and 0 <= p < i for p in parents), "parent order")
        depths.append(1 + max((depths[p] for p in parents), default=0))
    require(all(type(t) is int and 0 <= t < m + n for t in targets), "target")
    used = set(targets)
    for i in range(n - 1, -1, -1):
        if m + i in used:
            used.update(nodes[i][1])
    require(len(used) == m + n, "unused input or node")
    return max(depths)


def evaluate(case, inputs):
    _, nodes, targets, _ = case
    values = list(inputs)
    for fn, parents in nodes:
        result = fn(*(values[p] for p in parents))
        require(integer(result), "callback result")
        values.append(result)
    return tuple(values[t] for t in targets), values


def dispatch(inputs):
    # Hand out one worker at a time. Finish whole reservation rounds first.
    grants, idle, waiting = [], [], []
    for pos in range(0, 108, 9):
        capacity, *jobs = inputs[pos:pos + 9]
        require(min(capacity, *jobs) >= 0, "negative count")
        assigned = [0] * 8
        for turn in range(capacity - capacity % 8):
            i = turn % 8
            if assigned[i] < jobs[i]:
                assigned[i] += 1
        remaining = capacity - sum(assigned)
        for i in range(8):
            while assigned[i] < jobs[i] and remaining:
                assigned[i] += 1
                remaining -= 1
        grants.extend(assigned)
        idle.append(remaining)
        waiting.append(sum(jobs) - sum(assigned))
        require(sum(assigned) == min(capacity, sum(jobs)), "allocation conservation")
    return (*grants, *idle, *waiting, sum(idle), sum(waiting))


def rounded(numerator, denominator, scale):
    whole, remainder = divmod(scale * numerator, denominator)
    return whole + (2 * remainder >= denominator)


def standings(inputs):
    # Rank worst to best by sorting, assigning ties the mean occupied rank.
    rows = []
    for start in range(0, 156, 13):
        row = inputs[start:start + 13]
        hits, at_bats, earned, allowed, walks, outs = row[7:]
        require(min(row) >= 0 and at_bats and outs, "invalid totals")
        require(row[1] <= hits <= at_bats and row[6] <= outs, "inconsistent totals")
        rows.append((*row[:7], rounded(hits, at_bats, 1000), rounded(27 * earned, outs, 100),
                     rounded(3 * (allowed + walks), outs, 100)))
    points = [[] for _ in rows]
    for i, column in enumerate(zip(*rows)):
        order = sorted(range(12), key=column.__getitem__, reverse=i >= 8)
        a = 0
        while a < len(order):
            b = a + 1
            while b < len(order) and column[order[b]] == column[order[a]]:
                b += 1
            for team in order[a:b]:
                points[team].append(a + 1 + b)
            a = b
        require(sum(row[-1] for row in points) == 156, "category points")
    totals = [sum(row) for row in points]
    gaps = [max(totals) - score for score in totals]
    return tuple(p for row in points for p in row) + tuple(totals + gaps)


def examples(pools, league):
    # Six reservations leave four extra workers for the first unmet queue.
    site = (10, 1, 5, 4, 0, 3, 0, 1, 2)
    expected = (1, 5, 1, 0, 1, 0, 1, 1) * 12 + (0,) * 12 + (6,) * 12 + (0, 72)
    require(evaluate(pools, site * 12)[0] == expected, "priority example")
    # Team zero hits a half-unit in each rate. All three round up to team one's rates.
    a = (0,) * 7 + (1, 16, 1, 1, 0, 8)
    b = (0,) * 7 + (63, 1000, 169, 171, 0, 1350)
    c = (0,) * 7 + (1, 20, 2, 3, 0, 9)
    top, rest = (13,) * 7 + (23,) * 3, (13,) * 7 + (11,) * 3
    expected = top * 2 + rest * 10 + (160,) * 2 + (124,) * 10 + (0,) * 2 + (36,) * 10
    require(evaluate(league, a + b + c * 10)[0] == expected, "rounded tie example")


def replay(case, model):
    depth = validate(case)
    initial, nodes, targets, frames = case
    inputs = list(initial)
    outputs = []
    changes = []
    previous = None
    changed_parents = changed_nodes = 0
    for edits in frames:
        changes.append(sum(inputs[k] != v for k, v in edits.items()))
        for k, v in edits.items():
            inputs[k] = v
        result, current = evaluate(case, inputs)
        require(result == model(inputs), f"{model.__name__} at frame {len(outputs)}")
        if previous is not None:
            changed = [a != b for a, b in zip(previous, current)]
            for i, (_, parents) in enumerate(nodes, len(initial)):
                affected = any(changed[p] for p in parents)
                require(affected or not changed[i], "callback changed with identical inputs")
                changed_parents += affected
                changed_nodes += changed[i]
        previous = current
        outputs.append(result)
    if model is dispatch:
        require(max(changes) == 2 and changes.count(0) == 15, "sparse edits")
        require(outputs[40] == outputs[42] != outputs[41], "pool restoration")
        require(all(len({k // 9 for k in e}) <= 1 for e in frames), "cross-pool edit")
    else:
        require(min(changes[1:]) > len(inputs) // 2, "broad edits")
    summary = (len(initial), len(nodes), len(targets), depth, len(frames),
               len(frames) * len(nodes), sum(changes), changed_parents, changed_nodes)
    return outputs, summary


def main():
    models = {"render-queue-allocation": dispatch, "rotisserie-standings": standings}
    print("seed case inputs nodes targets depth frames evaluations edits affected changed")
    for seed in (1, 2):
        data = cases(seed)
        require(type(data) is dict and data.keys() == models.keys(), "case names")
        repeat = cases(seed)
        for name, model in models.items():
            case, again = data[name], repeat[name]
            outputs, stats = replay(case, model)
            require(case[0] == again[0] and case[2:] == again[2:], "generation changed")
            require([p for _, p in case[1]] == [p for _, p in again[1]], "topology changed")
            require((outputs, stats) == replay(again, model), "replay changed")
            print(seed, name, *stats)
        examples(data["render-queue-allocation"], data["rotisserie-standings"])


if __name__ == "__main__":
    main()
