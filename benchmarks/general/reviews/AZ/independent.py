"""Bounded memoization of observed, changeable reads across a queue of edits."""

from dataclasses import dataclass
from itertools import product


@dataclass
class Cost:
    calls: int = 0
    reads: int = 0
    discovery: int = 0
    add_attempts: int = 0
    varying: int = 0
    recorded: int = 0
    probes: int = 0
    insert_steps: int = 0
    created: int = 0
    retired: int = 0
    peak: int = 0
    resets: int = 0


class _Reads:
    def __init__(self, state, varying, cost):
        self.state = state
        self.varying = varying
        self.cost = cost
        self.path = {}

    def __getitem__(self, key):
        value = self.state[key]
        self.cost.reads += 1
        if self.varying is not None and key in self.varying:
            self.path[key] = value
            self.cost.recorded += 1
        return value


class _Node:
    __slots__ = ("key", "edges", "answer")

    def __init__(self):
        self.key = None  # Only integer keys occur. A leaf can hold None.
        self.edges = {}
        self.answer = None


def _match(records, state, c):
    for row in records:
        for k, v in row[0].items():
            c.probes += 1
            if state[k] != v:
                break
        else:
            return row
    return None


def replay(initial, queue, view, *, mode="tree", capacity=8):
    """Return ((ordered answers, final state), counters). Modes: direct, scan, tree."""
    if mode not in ("direct", "scan", "tree") or capacity < 1:
        raise ValueError("unknown mode or nonpositive capacity")
    c = Cost()
    state = initial.copy()
    varying = None
    if mode != "direct":
        varying = set()
        for patch in queue:
            for k, v in patch.items():
                c.discovery += 1
                if initial[k] != v:
                    varying.add(k)
                    c.add_attempts += 1
        c.varying = len(varying)

    answers = []
    records = []
    root = None
    size = 0
    for patch in queue:
        state.update(patch)
        if mode == "scan":
            record = _match(records, state, c)
            if record is not None:
                answers.append(record[1])
                continue
        elif mode == "tree":
            node = root
            while node is not None and node.key is not None:
                c.probes += 1
                node = node.edges.get(state[node.key])
            if node is not None:
                answers.append(node.answer)
                continue

        reads = _Reads(state, varying, c)
        c.calls += 1
        answer = view(reads)
        answers.append(answer)
        if mode == "direct":
            continue
        if size == capacity:
            c.retired = c.created
            c.resets += 1
            size = 0
            root = None
            records.clear()
        size += 1
        if mode == "scan":
            records.append((reads.path, answer))
            c.created += len(reads.path)
        else:
            if root is None:
                root = _Node()
            node = root
            for k, v in reads.path.items():
                c.insert_steps += 1
                if node.key is None:
                    node.key = k
                assert node.key == k
                child = node.edges.get(v)
                if child is None:
                    child = node.edges[v] = _Node()
                    c.created += 1
                node = child
            assert node.key is None
            node.answer = answer
        c.peak = max(c.peak, c.created - c.retired)
    return (tuple(answers), state), c


def blur(m):
    """All 36 interior pixels of the selected 8x8 tile, in row order."""
    start = 1 + 64 * m[0]
    px = [m[start + j] for j in range(64)]
    return tuple(sum(px[i + step] for step in (-9, -8, -7, -1, 0, 1, 7, 8, 9)) // 9
                 for r in range(1, 7) for i in range(8 * r + 1, 8 * r + 7))


def tail(m):
    return tuple(m[k] for k in range(1, 33)) + (m[0],)


def cases():
    state = {k: 0 for k in range(-4, 1)}
    state.update({1 + i: (31 * (i // 64) + 13 * i) % 256 for i in range(576)})
    for label in ("rotate", "front", "back", "wide", "overflow", "paint"):
        queue = []
        for i in range(256):
            tile = i % 8
            patch = {-1: i + 1}
            if label in ("front", "back"):
                rare = i % 64 < 4 if label == "front" else i % 64 >= 60
                tile = i % 4 + 4 * rare
            elif label == "wide":
                patch.update({-2: i, -3: i, -4: i})
            elif label == "overflow":
                tile = i % 9
            elif label == "paint" and i % 13 == 0:
                patch[1 + 64 * tile + i % 64] = (i * 3 + 1) % 256
            patch[0] = tile
            queue.append(patch)
        yield label, state, queue, blur
    # A changing final field defeats reuse. Every prefix field really varies.
    queue = [{0: i, 1 + i % 32: i // 224} for i in range(256)]
    yield "late-key", {i: 0 for i in range(33)}, queue, tail


def oracle(initial, queue, view):
    state = initial.copy()
    replies = []
    for patch in queue:
        state.update(patch)
        replies.append(view(state))
    return tuple(replies), state


def reference_runs(ref, state, queue, view):
    for name, fn, opts in (("adjacent", ref.adjacent, {}),
                           ("guard", ref.coalesce, {}),
                           ("open", ref.coalesce, {"guard": False})):
        answer, work = ref.measure(fn, state, queue, lambda m, _: view(m), **opts)
        yield name, answer, work


def small_checks(ref):
    def branch(m):
        t = m[0]
        if t == 0:
            return None
        return m[t], m[0], m[t], m[3]

    state = {0: 0, 1: 7, 2: -1, 3: 9}
    choices = ({}, {0: 1}, {0: 2}, {0: 0}, {1: 8, 2: 3}, {1: 7, 2: -1})
    for queue in product(choices, repeat=4):
        expected = oracle(state, queue, branch)
        for capacity in (1, 3):
            for mode in ("scan", "tree"):
                assert replay(state, queue, branch, mode=mode, capacity=capacity)[0] == expected
        if ref:
            assert ref.coalesce(state, queue, branch, guard=False) == expected
    for n in (0, 1, 7, 8, 63, 64, 65, 129):
        queue = [choices[(i * 5 + i // 7) % len(choices)] for i in range(n)]
        for view in (branch, lambda m: (), lambda m: m[3]):
            expected = oracle(state, queue, view)
            for mode in ("scan", "tree"):
                assert replay(state, queue, view, mode=mode)[0] == expected
            if ref:
                for _, actual, _ in reference_runs(ref, state, queue, view):
                    assert actual == expected


def main(ref=None):
    saved = []
    print("local: case Q W mode calls reads discovery adds varying recorded "
          "probes insert_steps created retired peak resets")
    if ref:
        print("reviewed: case mode calls reads checks recorded indexed keys runs "
              "masks probes intersections bypass")
    for name, state, queue, view in cases():
        frozen = state.copy(), [p.copy() for p in queue]
        expected = oracle(state, queue, view)
        for mode, capacity in (("direct", 8), ("scan", 8), ("tree", 8), ("tree", 64)):
            actual, c = replay(state, queue, view, mode=mode, capacity=capacity)
            assert actual == expected and actual[1] is not state
            saved.append((actual, expected))
            method = mode if mode == "direct" else mode + str(capacity)
            print("local", name, len(queue), sum(map(len, queue)), method, c.calls,
                  c.reads, c.discovery, c.add_attempts, c.varying, c.recorded,
                  c.probes, c.insert_steps, c.created, c.retired, c.peak, c.resets)
        if ref:
            for label, actual, w in reference_runs(ref, state, queue, view):
                assert actual == expected and actual[1] is not state
                saved.append((actual, expected))
                print("reviewed", name, label, w.calls, w.reads, w.checks,
                      w.recorded, w.indexed, w.keys, w.runs, w.masks, w.probes,
                      w.intersections, w.bypass)
        assert (state, queue) == frozen
    small_checks(ref)
    assert all(actual == expected for actual, expected in saved)
    print("All ordered results, final states and saved replies matched.")


if __name__ == "__main__":
    main()
