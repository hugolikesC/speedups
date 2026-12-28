"""Pass the original trial module and the competitor module, in that order."""

from collections import defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv

from improved import _drafts, _drawings, _paths, _sweep_jobs, improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def verify(methods, payload, case):
    answer = methods[0](payload)
    assert type(answer) is tuple and len(answer) == len(payload[-1])
    for fn in methods[1:]:
        actual = fn(payload)
        if not same(answer, actual):
            raise AssertionError((case, payload[0], fn.__name__, "reply mismatch"))
    return (answer, actual), structure(payload)


def structure(payload):
    # Independently count targets and branch points in the required subforest.
    kind, root, nodes, wanted = payload
    targets = set(wanted) - {0}
    needed = set()
    children = {}
    for node in targets:
        while node and node not in needed:
            needed.add(node)
            parent = nodes[node - 1][0]
            if parent:
                children[parent] = children.get(parent, 0) + 1
            node = parent
    checkpoints = targets | {i for i, degree in children.items() if degree > 1}
    assert len(checkpoints) <= max(0, 2 * len(targets) - 1)
    high = max(wanted, default=0)
    if kind == "jobs":
        if high and _sweep_jobs(nodes, wanted, high):
            assert high <= 4 * len(needed)
        saved = "-"
    else:
        slots = defaultdict(lambda: None)
        heads = _paths(slots, nodes, wanted)
        assert set(slots) == needed | {0}
        assert len(heads) <= len(targets)
        assert {i for i in needed if slots[i] <= 0} == checkpoints
        run = _drafts if kind == "draft" else _drawings
        run(root, nodes, slots, heads)
        assert {i for i in needed if type(slots[i]) is type(root)} == checkpoints
        saved = len(checkpoints)
    return len(wanted), high, len(targets), len(needed), saved


def small_cases():
    for kind, root in (("drawing", (0, -2, 3, 0, -5, 7)), ("draft", ""), ("jobs", 9)):
        yield kind, root, (), ()
        yield kind, root, (), (0,) * 9
    yield "draft", "", ((0, (0, "")), (1, (0, ""))), (2, 0, 1, 2)
    yield "draft", "abcdef", ((0, (0, "QRSTUV")), (1, (2, "xy")),
                             (2, (1, "\0!\x7f")), (2, (6, "")), (1, (4, "UV"))), (
                                 3, 4, 2, 0, 5, 3, 1)
    yield "jobs", 0, ((0, (0, 0)), (1, (0, 0)), (1, (4, 0)), (2, (0, 5))), (4, 3, 0, 2, 1)
    # Exhaust every four-node parent assignment in several discovery orders.
    changes = (
        ("drawing", (3, 2, -1, 4, 0, 9),
         ((0, 2, -1, 0, 3, 7), (2, 1, 0, 1, -8, 4),
          (0, 0, 0, 0, 3, -2), (1, 0, 0, -1, 4, 1))),
        ("draft", "abcdef", ((1, "XY"), (2, "Z"), (0, "12345"), (1, "abcde"))),
        ("jobs", 17, ((0, 2), (99, 6), (105, 0), (8, 10))),
    )
    for parents in product(*(range(i) for i in range(1, 5))):
        for kind, root, edits in changes:
            for wanted in ((4,), (4, 3, 4), (0, 1, 4, 2, 3), (3, 4, 2, 1, 3, 0)):
                yield kind, root, tuple(zip(parents, edits)), wanted


def mixed_cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for n in (19, 113, 377):
        parents = tuple(i - 1 if pick(3) else pick(i) for i in range(1, n + 1))
        matrices = tuple(tuple(pick(5) - 2 for _ in range(6)) for _ in parents)
        times = tuple((pick(1000), pick(80)) for _ in parents)
        edits = []
        for _ in parents:
            size = pick(33)
            edits.append((pick(33 - size), chr(pick(128)) * size))
        for wanted in ((n, n, n // 2, 0), tuple(range(n, -1, -1)),
                       tuple(pick(n + 1) for _ in range(35))):
            yield "jobs", 6, tuple(zip(parents, times)), wanted
            yield "drawing", (1, 0, 0, 1, 4, -5), tuple(zip(parents, matrices)), wanted
            yield "draft", "abcdefghijklmnop" * 2, tuple(zip(parents, edits)), wanted


def main(trial_path, rival_path):
    trial = load("parent_trial", trial_path)
    rival = load("parent_rival", rival_path)
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    count = 0
    print("Case, requests, highest ID, distinct nonroot targets, required nodes, checkpoints")
    for seed in (1, 2):
        for key, payload in trial.cases(seed).items():
            replies, stats = verify(methods, payload, (seed, key))
            saved.append(replies)
            print(seed, key, *stats)
            count += 1
        for i, payload in enumerate(mixed_cases(seed)):
            verify(methods, payload, ("mixed", seed, i))
            count += 1
    for i, payload in enumerate(small_cases()):
        verify(methods, payload, ("small", i))
        count += 1

    chain = ("draft", "a" * 1024,
             tuple((i, (i % 1024, "Z")) for i in range(1200)), (1200, 1200, 0))
    # Each requested job has just one parent under the root. The ordered
    # sweep bound is tight here, since six jobs in every eight are unrelated.
    gaps = ("jobs", 1, tuple((i - 1 if i % 8 == 0 else 0, (i, 7))
                             for i in range(1, 1025)), tuple(range(8, 1025, 8)))
    sparse = ("drawing", (-2, 0, 0, 3, 4, 0),
              tuple((0, (1, 0, 0, -1, i, -i)) for i in range(1500)), (1500, 7, 1500))
    for key, job in (("chain", chain), ("gaps", gaps), ("sparse", sparse)):
        _, stats = verify(methods, job, key)
        print(key, *stats)
        count += 1
    assert all(same(a, b) for a, b in saved)
    print("All five implementations agree on complete typed replies for", count, "cases.")


if __name__ == "__main__":
    main(*argv[1:])
