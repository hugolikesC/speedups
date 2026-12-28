"""Compare complete maps, including their types, order and multiplicities."""

import importlib.util
import sys

from workloads import cases, label, special


def reference(job):
    tag, root, nodes, wanted = job
    assert tag == "draft" and type(root) is str and root.isascii()
    assert type(nodes) is tuple and type(wanted) is tuple
    frames = [root]
    for parent, (start, text) in nodes:
        assert type(parent) is int and 0 <= parent < len(frames)
        assert type(start) is int and 0 <= start <= len(root) - len(text)
        assert type(text) is str and text.isascii()
        cells = list(frames[parent])
        for offset, tile in enumerate(text, start):
            cells[offset] = tile
        frames.append("".join(cells))
    assert all(type(i) is int and 0 <= i < len(frames) for i in wanted)
    return tuple(frames[i] for i in wanted)


def compare(program, job, case):
    expected = reference(job)
    for method in (program.direct, program.strong, program.optimized, special):
        actual = method(job)
        assert type(actual) is tuple and len(actual) == len(expected), (case, method)
        for i, (frame, correct) in enumerate(zip(actual, expected)):
            assert type(frame) is str and frame == correct, (case, method, i)
    return actual, expected


def edges():
    yield "draft", "", (), ()
    yield "draft", "gg", (), (0, 0)
    nodes = ((0, (0, "abc")), (1, (1, "de")), (2, (3, "Z")),
             (1, (0, "K")), (2, (0, "1234")), (5, (2, "aa")))
    yield "draft", "....", nodes, (6, 4, 3, 4, 0, 6)
    yield "draft", "....", nodes, (5, 0, 1, 2, 3, 4, 6)
    yield "draft", "....", nodes, (2, 2)
    yield "draft", "....", nodes, ()
    chain = tuple((i, (i % 8, "fp"[i % 2])) for i in range(400))
    yield "draft", "gggggggg", chain, (400, 3, 0, 112, 399, 3, 1)


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed", path)
    program = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(program)
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved = []
    previous = {}
    for seed in (1, 2):
        workloads = cases(seed)
        assert list(workloads) == ["ordinary", "adverse"]
        assert cases(seed) == workloads
        for name, job in workloads.items():
            assert previous.get(name) != job
            assert len(repr(job)) < 2**20
            actual, expected = compare(program, job, (seed, name))
            assert len(repr(actual)) < 2**20
            saved.append((actual, expected))
            print(seed, name, len(job[2]), "nodes", len(actual), "maps",
                  len(set(job[3])), "distinct requests")
        previous = workloads
    for i, job in enumerate(edges()):
        saved.append(compare(program, job, ("edge", i)))
    assert all(a == b for a, b in saved)
    print(len(saved), "jobs passed")


if __name__ == "__main__":
    main(sys.argv[1])
