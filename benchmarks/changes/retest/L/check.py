"""Independent output checks and full-stream direct timings. Python 3.10+."""
from collections import defaultdict
from copy import deepcopy
from statistics import median
from time import perf_counter_ns
import sys

from cases import cases, placement, preview


def proof_reference(state):
    # Blend with nonnegative integer weights. Round by comparing the remainder
    # with half the denominator, independently of the signed-difference formula.
    result = {}
    for name, raw in state.items():
        if not name.startswith("source/"):
            continue
        tile = name[7:]
        layer = state["layer/" + tile]
        mask = state.get("mask/" + tile, bytes(64))
        data = bytearray()
        for i in range(64):
            w = mask[i] * state["opacity"]
            total = (255**2 - w) * raw[i] + w * layer[i]
            q, r = divmod(total, 255**2)
            data.append(q + (2*r > 255**2))
        result["proof/" + tile] = bytes(data)
    return result


def atlas_reference(state):
    # Partition all icons into rows, then place all rows from their full heights.
    gap = state["gap"]
    shelves = [[]]
    for name in state["order"].split():
        size = state.get("size/" + name)
        if size is None:
            continue
        w, h = (size, size) if type(size) is int else size
        if w > state["width"]:
            continue
        row = shelves[-1]
        if sum(a + gap for _, a, _ in row) + w > state["width"]:
            shelves.append([])
        shelves[-1].append((name, w, h))
    boxes = {}
    top = 0
    for row in shelves:
        left = 0
        for name, w, h in row:
            boxes["box/" + name] = ",".join(map(str, (left, top, w, h)))
            left += w + gap
        top += max((h for _, _, h in row), default=0) + gap
    return boxes


def verify(case, reference):
    name, evaluate, initial, frames = case
    assert type(name) is str and name.startswith("l-")
    assert type(initial) is dict and type(frames) is list
    assert all(type(k) is str and type(v) in (str, bytes, int) for k, v in initial.items())
    before = deepcopy((initial, frames))
    state = initial
    outputs = []
    footprints = defaultdict(set)
    for delta, requests in frames:
        assert type(delta) is dict and type(requests) is list
        assert all(type(k) is str and (v is None or type(v) in (str, bytes, int))
                   for k, v in delta.items())
        state = {k: v for k, v in (state | delta).items() if v is not None}
        expected = reference(state)
        row = []
        for request in requests:
            assert type(request) is str
            reads = set()

            def read(k):
                assert type(k) is str
                reads.add(k)
                return state.get(k)

            actual = evaluate(request, read)
            wanted = expected.get(request)
            assert type(actual) is type(wanted) and actual == wanted, (name, request)
            footprints[request].add(frozenset(reads))
            row.append(wanted)
        outputs.append(row)
    assert any(len(sets) > 1 for sets in footprints.values())
    assert (initial, frames) == before
    return outputs


def direct(evaluate, initial, frames):
    state = initial.copy()
    result = []
    for delta, requests in frames:
        for k, v in delta.items():
            if v is None:
                state.pop(k, None)
            else:
                state[k] = v
        result.append([evaluate(request, state.get) for request in requests])
    return result


def boundaries():
    ramp = bytes([0, 127, 128, 255]) * 16
    s = {"opacity": 255, "source/a": bytes(64), "layer/a": bytes([255])*64}
    assert preview("proof/a", s.get) == bytes(64)
    s["mask/a"] = ramp
    assert preview("proof/a", s.get) == ramp
    s["source/a"], s["layer/a"] = s["layer/a"], s["source/a"]
    assert preview("proof/a", s.get) == bytes(255-x for x in ramp)
    s["opacity"] = 0
    assert preview("proof/a", s.get) == s["source/a"]
    s["opacity"] = 180
    del s["layer/a"]
    assert preview("proof/a", s.get) == s["source/a"]
    assert preview("proof/missing", s.get) is None

    s = {"order": "a b wide c", "width": 11, "gap": 1,
         "size/a": 5, "size/b": bytes((5, 7)), "size/wide": 12, "size/c": 3}
    assert placement("box/b", s.get) == "6,0,5,7"
    assert placement("box/wide", s.get) is None
    assert placement("box/c", s.get) == "0,8,3,3"
    del s["size/b"]
    assert placement("box/b", s.get) is None
    assert placement("box/c", s.get) == "6,0,3,3"


def check(seed):
    boundaries()
    pair = list(cases(seed))
    assert pair == list(cases(seed))
    assert [c[0] for c in pair] == ["l-mask-preview", "l-icon-atlas"]
    for case, reference in zip(pair, (proof_reference, atlas_reference)):
        name, evaluate, initial, frames = case
        wanted = verify(case, reference)
        if reference is proof_reference:
            # A hidden layer is edited while there are no output requests.
            tile = "proof/4,2"
            a, b, c = (wanted[i][frames[i][1].index(tile)] for i in (14, 15, 17))
            assert not wanted[16] and b == initial["source/4,2"]
            assert len({a, b, c}) == 3
        else:
            assert sum(v is None for frame in wanted for v in frame) == 1
        times = []
        for trial in range(9):
            start = perf_counter_ns()
            output = direct(evaluate, initial, iter(frames))
            elapsed = perf_counter_ns() - start
            assert output == wanted
            del output
            if trial >= 2:
                times.append(elapsed)
        print(name, len(frames), "frames,", sum(map(len, wanted)), "answers,",
              f"{median(times)/1e6:.3f} ms median direct")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks")
    check(int(sys.argv[1]) if len(sys.argv) > 1 else 313)
