"""Compare every snapshot with a complete graph traversal and geometric identities."""
import json
import random

from app import case, direct


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def integer(value):
    return type(value) is int and abs(value) <= 10**18


def validate(initial, nodes, targets, names, frames):
    require(all(type(x) is tuple for x in (initial, nodes, targets, names)), "tuple API")
    require(type(frames) is list and frames[0] == {}, "initial frame")
    m = len(initial)
    require((m, len(nodes), len(targets), len(frames)) == (144, 404, 68, 120), "shape")
    require(all(map(integer, initial)), "initial coordinates")
    require(len(set(names)) == len(names) == len(targets), "name count")
    require(all(type(s) is str for s in names), "label type")
    require(all(type(t) is int and m <= t < m + len(nodes) for t in targets), "targets")
    live = set(targets)
    for j in reversed(range(len(nodes))):
        fn, parents = nodes[j]
        require(m + j in live and callable(fn) and type(parents) is tuple, ("node", j))
        require(all(type(p) is int and 0 <= p < m + j for p in parents), ("parents", j))
        live.update(parents)
    require(len(live) == m + len(nodes), "unused input")
    for frame in frames:
        require(type(frame) is dict, "edits")
        require(all(type(i) is int and 0 <= i < m and integer(v)
                    for i, v in frame.items()), "edit payload")


def traverse(nodes, coords):
    values = list(coords)
    for fn, parents in nodes:
        result = fn(*(values[p] for p in parents))
        require(integer(result), ("intermediate", len(values)))
        values.append(result)
    return values


def geometry(coords, metrics):
    # Check floors by inequalities, independently of the graph's arithmetic.
    for strip in range(4):
        points = [coords[i:i + 3] for i in range(36 * strip, 36 * (strip + 1), 3)]
        block = metrics[17 * strip:17 * (strip + 1)]
        gaps = block[:11]
        require(block[11:13] == (sum(gaps), max(gaps)), "path or largest gap")
        for a, b, d in zip(points, points[1:] + points[:1], gaps + (block[13],)):
            square = sum((u - v) ** 2 for u, v in zip(a, b))
            require(d >= 0 and d ** 2 <= square < (d + 1) ** 2, "distance")
        for axis, mean in zip(zip(*points), block[14:]):
            require(12 * mean <= sum(axis) < 12 * (mean + 1), "centroid")


def wire(names, metrics):
    rows = sorted(zip(names, metrics))
    return (json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
            + "\n").encode("ascii")


def replay(initial, nodes, targets, names, frames, dense=False):
    model = direct(initial, names)
    state = list(initial)
    saved = []
    input_changes = output_changes = byte_count = invalidated = 0
    previous = None
    for tick, frame in enumerate(frames):
        if dense and tick:
            require(len(frame) > len(state) // 2, ("sparse frame", tick))
            require(all(state[i] != v for i, v in frame.items()), "redundant edit")
            input_changes += len(frame)
        for i, v in frame.items():
            state[i] = v
        values = traverse(nodes, state)
        metrics = tuple(values[t] for t in targets)
        geometry(state, metrics)
        if previous is not None:
            output_changes += sum(previous[t] != values[t] for t in targets)
            # A one-frame cache misses when the tuple of argument values changes.
            invalidated += sum(any(previous[p] != values[p] for p in parents)
                               for _, parents in nodes)
        previous = values
        expected = wire(names, metrics)
        edits = frame.copy()
        actual = model.apply(edits)
        require(type(actual) is bytes and actual == expected, ("wire", tick))
        require(tuple(edits.items()) == tuple(frame.items()), "modified edits")
        edits.clear()
        unchanged = model.apply({})
        require(type(unchanged) is bytes and unchanged == expected, ("empty edit", tick))
        saved.append((actual, expected))
        byte_count += len(actual)
    require(all(a == b for a, b in saved), "retained bytes")
    if dense:
        transitions = len(frames) - 1
        print(f"inputs {input_changes}/{len(initial) * transitions}  "
              f"arguments {invalidated}/{len(nodes) * transitions}  "
              f"metrics {output_changes}/{len(targets) * transitions}  bytes {byte_count}")


def main():
    before = random.getstate()
    for seed in (1, 2):
        sample = case(seed)
        validate(*sample)
        require(sample == case(seed), "reproducibility")
        print(f"Seed {seed}  ", end="")
        replay(*sample, dense=True)

    initial, nodes, targets, names, _ = sample
    odd = ("2", "10", '"', "\\", "\n", "\ue000", "\U00010000", "\ud800",
           "\U0001f600", "\ud83d\ude00", "", "\x00", "%", "%%", "%d", "%(x)s", "%*.*f")
    labels = odd + tuple(reversed(names[len(odd):]))
    # The first nonzero gap squared is 200000001**2 - 1. Float sqrt can round up.
    edge = {3: 200000000, 4: 20000, 35: -1, 36: 3, 37: 4, 143: -13}
    frames = [{}, dict.fromkeys(range(len(initial)), 0), edge, edge.copy(), {},
              {i: initial[i] for i in reversed(range(len(initial)))}]
    replay(initial, nodes, targets, labels, frames)
    require(random.getstate() == before, "global random state changed")
    print("All checks passed")


if __name__ == "__main__":
    main()
