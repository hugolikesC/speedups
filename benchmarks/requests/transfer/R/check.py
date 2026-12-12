"""Fresh recursive evaluation of the guide schedule, including hidden details."""
import random
from itertools import permutations

from workload import cases, special


def require(ok, info):
    if not ok:
        raise AssertionError(info)


def string(value):
    return type(value) is str and len(value) <= 2048


def reference(inputs, count, compute, requests):
    memo, heights, calls = {}, {}, {}

    def visit(q):
        if q in memo:
            return memo[q]
        height = 1
        edges = []

        def read(i):
            require(type(i) is int and 0 <= i < len(inputs), ("read", i))
            edges.append(("input", i))
            return inputs[i]

        def ask(p):
            nonlocal height
            require(type(p) is int and 0 <= p < q, ("edge", q, p))
            edges.append(("question", p))
            result = visit(p)
            height = max(height, heights[p] + 1)
            return result

        value = compute(q, read, ask)
        require(string(value) and height <= 24, ("value or depth", q))
        memo[q], heights[q], calls[q] = value, height, tuple(edges)
        return value

    expected = tuple(map(visit, requests))
    reached = calls.copy()
    # Visit all dormant questions after recording the actual demand.
    full = tuple(map(visit, range(count)))
    return expected, full, reached, max(heights.values())


def equal(actual, expected, info):
    require(type(actual) is tuple and all(map(string, actual)) and actual == expected, info)


def audit(sample):
    initial, count, compute, frames = sample
    require(type(initial) is tuple and len(initial) == 690 and all(map(string, initial)), "inputs")
    require(type(count) is int and count == 474 and callable(compute), "count")
    require(type(frames) is list and 60 <= len(frames) <= 160, "frames")
    board = special(initial, count, compute)
    shadow = special(initial, count, compute)
    state, saved, last = list(initial), [], {}
    requested = reached = switches = depth = 0
    pages = [tuple(range(i, min(i + 180, count))) for i in range(0, count, 180)]
    for tick, frame in enumerate(frames):
        require(type(frame) is tuple and len(frame) == 2, "frame")
        updates, page = frame
        require(type(updates) is dict and type(page) is tuple and len(page) <= 200, "batch")
        require(all(type(q) is int and 0 <= q < count for q in page), "query")
        for i, value in updates.items():
            require(type(i) is int and 0 <= i < len(state) and string(value), "edit")
            state[i] = value
        expected, full, active, height = reference(state, count, compute, page)
        edits = updates.copy()
        reply = board.apply(edits, page)
        equal(reply, expected, ("page", tick))
        require(tuple(edits.items()) == tuple(updates.items()), "changed edits")
        edits.clear()
        edits[0] = "ja"
        saved.append((reply, expected))

        # Different demand and edit order on the second, independent instance.
        rev = dict(reversed(tuple(updates.items())))
        for i, ids in enumerate(pages):
            actual = shadow.apply(rev if not i else {}, ids)
            equal(actual, full[ids[0]:ids[-1] + 1], ("all questions", tick, i))
        requested += len(page)
        reached += len(active)
        switches += sum(q in last and last[q] != trace for q, trace in active.items())
        last.update(active)
        depth = max(depth, height)
    require(all(result == expected for result, expected in saved), "retained answers")
    require(2000 <= requested <= 20000 and reached <= 80000 and switches, "coverage")
    print(f"{requested} requests, {reached} reached, {switches} changed call sequences, depth {depth}")


def transitions(sample):
    initial, count, compute, _ = sample
    state = list(initial)
    board = special(initial, count, compute)

    def step(edits, page=(), literal=()):
        for i, value in edits.items():
            state[i] = value
        expected = reference(state, count, compute, page)[0]
        equal(expected, literal, "hand-worked example")
        equal(board.apply(edits, page), expected, ("transition", page))

    # The first group starts with two complete languages.
    changes = {0: "de es"}
    for j, source in enumerate(("A", "B", "C", "D")):
        changes[1 + j] = source
        for lang in range(2):
            i = 5 + 16 * lang + 4 * j
            changes[i] = changes[i + 2] = source
            changes[i + 1] = changes[i + 3] = source.lower()
    view = (44, 45, 46, 470, 471, 45)
    ready = ("ready", "", "", "", "", "")
    step(changes, view, ready)
    step({6: " ", 22: "new"}, view, ("translate", "de", "A", "G01", "", "de"))
    step({0: "es fr"}, view, ("translate", "fr", "A", "", "", "fr"))
    step({0: ""})
    step({6: "neu", 24: "new"})
    step({8: " neu "})
    step({}, (36, 4, 44, 8), ("off", "neu", "held", "new"))
    step({0: "es de"}, view, ready)
    step({1: "A2"}, view, ("translate", "es", "A2", "", "G01", "es"))
    step({0: "de es"}, view, ("translate", "de", "A2", "G01", "", "de"))
    # Reusing the old wording still needs approval against the changed source.
    step({5: "A2", 21: "A2"}, view, ("review", "de", "neu", "G01", "", "de"))
    step({7: "A2", 23: "A2"}, view, ready)
    step({6: "界" * 2048}, (4,), ("界" * 2048,))
    step({8: "界" * 2048}, view, ready)
    step({0: "  de  es  ", 6: " neu ", 8: "neu"}, view, ready)

    # All 65 ordered subsets. German and Spanish are ready, the others empty.
    for size in range(5):
        for order in permutations(("de", "es", "fr", "ja"), size):
            pending = next((lang for lang in order if lang in ("fr", "ja")), "")
            stage = "translate" if pending else "ready" if order else "held"
            step({0: " ".join(order)}, (44, 45, 46, 472, 473),
                 (stage, pending, "A2" if pending else "",
                  "G01" if pending == "fr" else "", "G01" if pending == "ja" else ""))
    restarted = special(tuple(state), count, compute)
    page = tuple(range(count - 1, -1, -3))
    equal(restarted.apply({}, page), reference(state, count, compute, page)[0], "restart")


def main():
    before = random.getstate()
    for seed in (1, 2):
        data = cases(seed)
        require(type(data) is dict and list(data) == ["gallery-translation-board"], "case")
        sample = data["gallery-translation-board"]
        print(f"Seed {seed}  ", end="")
        audit(sample)
        transitions(sample)
        require(data == cases(seed), "reproducibility or ownership")
    require(random.getstate() == before, "global randomness")
    print("All checks passed")


if __name__ == "__main__":
    main()
