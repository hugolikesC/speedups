"""Independent snapshot semantics plus adversarial edit and fallback checks."""

from itertools import product

from experiment import demand, dense_chain, direct


def literal(initial, program):
    state = initial
    for i, stage in enumerate(program):
        by_slot = {d: (sources, f) for d, sources, f in stage}

        def value(j):
            if j not in by_slot:
                return state[j]
            sources, f = by_slot[j]
            return f(i, tuple(map(state.__getitem__, sources)))

        state = tuple(map(value, range(len(initial))))
    return state


def verify(initial, program):
    saved = tuple(program)
    expected = literal(initial, program)
    assert direct(initial, program)[0] == expected
    for guard in (None, 1, 8):
        actual, w = demand(initial, program, guard)
        assert actual == expected
        assert w.scans + w.cut + w.prefix == len(program)
        assert w.stages == w.prefix + w.groups
        assert w.retained <= w.tests <= sum(map(len, program[w.prefix + w.cut:]))
        assert w.calls == w.retained + sum(map(len, program[:w.prefix]))
        assert w.reads == w.links + sum(len(src) for stage in program[:w.prefix]
                                        for _, src, _ in stage)
        assert tuple(program) == saved
    return actual


def main():
    stamp = ((0, (), lambda i, a: i + 2),)
    add = ((0, (0,), lambda i, a: a[0] + 1),)
    double = ((0, (0,), lambda i, a: 2 * a[0]),)
    program = [stamp, add, double, add]
    saved = verify((0,), program)
    assert saved == (7,)
    program.insert(0, stamp)  # dead, but shifts the surviving stamp by one
    assert verify((0,), program) == (9,)
    assert demand((0,), program)[1].cut == 1
    program[-2], program[-1] = program[-1], program[-2]
    assert verify((0,), program) == (10,)
    del program[:2]
    assert verify((0,), program) == (4,)
    del program
    assert saved == (7,)

    def copy(i, a):
        return a[0]

    swap = ((0, (1,), copy), (1, (0,), copy))
    shadow = swap + double
    mix = ((1, (1, 0, 1), lambda i, a: 10 * a[0] - a[1] + a[2] + i),)
    conditional = ((0, (1, 0), lambda i, a: 7 if a[0] < 0 else a[1]),)
    reset = ((1, (), lambda i, a: -1), (0, (), lambda i, a: 3))
    assert verify((9, 5), [stamp, swap, stamp]) == (4, 2)
    assert verify((9, 5), [shadow]) == (18, 9)
    assert demand((9, 5), [shadow])[1].tests == 2
    assert verify((9, 5), [stamp, conditional]) == (2, 5)
    assert verify((9, 5), [mix]) == (9, 46)
    assert verify((), []) == ()
    choices = (stamp, add, double, swap, swap[::-1], shadow, mix, conditional, reset)
    count = 0
    for size in range(5):
        for program in product(choices, repeat=size):
            verify((3, -2), program)
            count += 1

    for hidden in (False, True):
        initial, program = dense_chain(hidden)
        verify(initial, program)
        assert demand(initial, program)[1].prefix == 88
        assert demand(initial, program, None)[1].cut == (87 if hidden else 0)
    print(count, "exhaustive programs plus edit and guard checks passed")


if __name__ == "__main__":
    main()
