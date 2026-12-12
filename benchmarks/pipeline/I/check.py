"""Full graph replay, wire comparisons and hand-scored tie breaks."""

import json
from app import case, direct


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def legal(value):
    return (value is None or type(value) is str or
            (type(value) is int and -(10**18) <= value <= 10**18))


def validate(spec):
    require(type(spec) is tuple and len(spec) == 5, "case")
    initial, nodes, targets, names, frames = spec
    require(all(type(x) is tuple for x in spec[:4]), "fixed tuples")
    require(len(initial) == 16 * 16 and all(legal(x) for x in initial), "inputs")
    for base in range(0, len(initial), 16):
        points = initial[base:base + 12:3]
        require(all(p in (0, 1, 2, 3, 4, 6) for p in points), "prior points")
        require(8 <= sum(points) <= 12, "four completed fixtures")
        require(sum(initial[base + 1:base + 12:3]) == 0, "balanced goal differences")
        require(initial[base + 12:base + 16] == (0, 0, 0, 0), "kickoff")
    require(150 <= len(nodes) <= 2600, "graph size")
    require(32 <= len(targets) == len(names) <= 180, "output count")
    require(all(type(s) is str for s in names) and len(set(names)) == len(names), "names")
    require(type(frames) is list and 70 <= len(frames) <= 160 and frames[0] == {}, "frames")
    require(20000 <= len(nodes) * len(frames) <= 160000, "full evaluations")
    for edits in frames:
        require(type(edits) is dict, "edits")
        for slot, value in edits.items():
            require(type(slot) is int and 0 <= slot < len(initial) and slot % 16 >= 12,
                    "live score slot")
            require(type(value) is int and 0 <= value <= 10**18, "replacement")

    # Trace the affected targets back through all edges to each input.
    effects = [set() for _ in range(len(initial) + len(nodes))]
    for position, slot in enumerate(targets):
        require(type(slot) is int and 0 <= slot < len(effects), "target")
        effects[slot].add(position)
    for j in range(len(nodes) - 1, -1, -1):
        pair = nodes[j]
        require(type(pair) is tuple and len(pair) == 2, "node pair")
        fn, parents = pair
        require(callable(fn) and type(parents) is tuple and parents, "node")
        index = len(initial) + j
        for p in parents:
            require(type(p) is int and 0 <= p < index, "edge")
            effects[p].update(effects[index])
    require(all(effects), "dead input or node")
    for i, positions in enumerate(effects[:len(initial)]):
        require(all(pos // 10 == i // 16 for pos in positions), "cross-pool dependency")
        require(len(positions) <= 7, "unexpectedly broad input")


def traverse(inputs, nodes, targets):
    values = list(inputs)
    for fn, parents in nodes:
        result = fn(*(values[p] for p in parents))
        require(legal(result), "intermediate")
        values.append(result)
    return tuple(values[t] for t in targets)


def wire(names, result):
    rows = sorted(zip(names, result))
    return (json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
            + "\n").encode("ascii")


def replay(seed):
    spec = case(seed)
    validate(spec)
    initial, nodes, targets, names, frames = spec
    other = case(seed)
    require(initial == other[0] and spec[2:] == other[2:], "reproducible data")
    require([p for _, p in nodes] == [p for _, p in other[1]], "reproducible graph")
    board = direct(initial, names)
    inputs = list(initial)
    saved = []
    unchanged = reversals = 0
    for frame in frames:
        for index, value in frame.items():
            reversals += value < inputs[index]
            inputs[index] = value
        fields = traverse(inputs, nodes, targets)
        require(fields == traverse(inputs, other[1], targets), "repeated calculation")
        expected = wire(names, fields)
        request = dict(frame)
        actual = board.apply(request)
        require(type(actual) is bytes and actual == expected, "full JSON")
        require(request == frame, "caller edits mutated")
        request.clear()
        request[12] = 10
        if saved and expected == saved[-1][1]:
            unchanged += 1
        saved.append((actual, expected))
    require(all(actual == expected for actual, expected in saved), "retained output")
    require(sum(inputs[i] for i in range(len(inputs)) if i % 16 >= 12) == 88, "final goals")
    require(reversals == 3, "cancelled goals")
    print(seed, len(frames), "polls,", unchanged, "unchanged,", reversals, "score decreases")


def examples():
    initial, nodes, targets, names, _ = case(1)
    # Four teams that drew both prior fixtures 0–0.
    start = (2, 0, 0) * 4 + (0, 0, 0, 0) + initial[16:]
    names = ("é", "z", '"', "\\", "\ud800") + names[5:]
    board, isolated = direct(start, names), direct(start, names)
    inputs = list(start)
    opening = ("0–0", "0–0", 3, 1, 3, 2, 3, 3, 3, 4)
    away = ("0–1", "0–0", 2, 4, 5, 1, 3, 2, 3, 3)
    tied = ("1–1", "2–2", 3, 3, 3, 4, 3, 1, 3, 2)
    wins = ("2–0", "1–0", 5, 1, 2, 4, 5, 2, 2, 3)
    high = ("10–9", "0–0", 5, 1, 2, 4, 3, 2, 3, 3)
    first = isolated.apply({})
    require(first == wire(names, traverse(start, nodes, targets)), "initial output")
    for edits, answer in (
        ({}, opening), ({13: 1}, away), ({13: 1}, away), ({}, away),
        ({12: 1, 14: 2, 15: 2}, tied),
        ({12: 2, 13: 0, 14: 1, 15: 0}, wins),
        ({12: 0, 14: 0}, opening), ({12: 10, 13: 9}, high),
        ({12: 0, 13: 0}, opening),
    ):
        for slot, value in edits.items():
            inputs[slot] = value
        output = traverse(inputs, nodes, targets)
        require(output[:10] == answer, "hand-scored standings")
        require(board.apply(edits) == wire(names, output), "raw name order or replacement")
        require(isolated.apply({}) == first, "independent boards")


if __name__ == "__main__":
    examples()
    for current_seed in (1, 2):
        replay(current_seed)
