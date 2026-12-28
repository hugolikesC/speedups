"""Independent replay, work-bound checks, and chunk boundary regressions."""

from itertools import product
from operator import and_, or_, xor

from experiment import Circuit, Model, cases, oracle


def pulse():
    model = Model((0, 1))
    a = model.gate(and_, 0, 1)
    b = model.gate(xor, a, 1)
    edits = ((0, 1, (a, b)), (0, 0, (a, b)))
    engine = Circuit(model.inputs, model.gates)
    assert engine.run(edits, "packed") == ((0, (1, 0)), (1, (0, 1)))
    assert engine.state == [0, 1, 0, 1]


def exhaustive():
    # Independent expected gate and edge counts from all node transitions.
    count = 0
    for ops in product((and_, or_, xor), repeat=3):
        model = Model((0, 1))
        model.gate(ops[0], 0, 1)
        model.gate(ops[1], 0, 2)
        model.gate(ops[2], 2, 3)
        model.gate(xor, 4, 4)
        watch = (0, 1, 2, 3, 4, 5, 0)
        initial = oracle(model, ())[1]
        for codes in product(range(4), repeat=4):
            queue = tuple((c // 2, c % 2, watch) for c in codes)
            replies, final = oracle(model, queue)
            prev = initial
            flips = [0] * 6
            for _, bits in replies:
                for i in range(6):
                    flips[i] += int(prev[i] != bits[i])
                prev = bits
            gates = edges = 0
            for _, a, b in model.gates:
                gates += int(bool(flips[a] or flips[b]))
                edges += int(bool(flips[a])) + int(bool(flips[b]))
            direct = Circuit(model.inputs, model.gates)
            packed = Circuit(model.inputs, model.gates)
            assert direct.run(queue, "direct") == packed.run(queue, "packed") == replies
            assert direct.state == packed.state == final
            assert (packed.work.gates, packed.work.edges) == (gates, edges)
            assert packed.work.commits == sum(bool(v) for v in flips)
            assert 0 <= direct.work.edges - edges <= 2 * (direct.work.gates - gates)
            count += 1
    return count


def boundaries():
    _, model, sweep = next(cases())
    queue = sweep[:32] + ((0, 0, ()),) * 32 + sweep[32:] + ((0, 1, (0, 0)),)
    expected, final = oracle(model, queue)
    engines = [Circuit(model.inputs, model.gates) for _ in range(3)]
    for engine, mode in zip(engines, ("direct", "packed", "guard")):
        assert engine.run((), mode) == ()
        assert engine.run(queue, mode) == expected
        assert engine.state == final
    assert engines[-1].work.packs == 2
    for cut in (1, 2, 3, 4, 15, 30, 31, 32, 33, 63, 64, 65, 96):
        a, b = (Circuit(model.inputs, model.gates) for _ in range(2))
        saved = a.run(queue[:cut], "packed")
        assert b.run(queue, "guard") == expected
        assert a.run(queue[cut:], "guard") == expected[cut:]
        assert a.state == b.state == final
        del a, b
        assert saved == expected[:cut]


if __name__ == "__main__":
    pulse()
    boundaries()
    print("Checked", exhaustive(), "circuit/queue pairs plus pulse and boundary cases.")
