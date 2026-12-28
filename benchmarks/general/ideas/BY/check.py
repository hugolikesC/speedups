"""Small exhaustive order, identity and eviction checks."""

from itertools import product

from experiment import Revision, audit, broadcast, make


def render(data):
    lines, sep = data
    return sep.join(lines)


def main():
    lines = (b"north", b"south")
    a = Revision((lines, b" "))
    b = Revision((lines, b"/"))
    twin = Revision((lines, b" "))
    assert a.data == twin.data and a != twin

    # Every sequence of 0..5 jobs, every division into nonempty batches.
    cases = 0
    for n in range(6):
        for jobs in product((a, b, twin), repeat=n):
            for cuts in product((False, True), repeat=max(0, n - 1)):
                ends = [0] + [i for i, cut in enumerate(cuts, 1) if cut] + [n]
                batches = tuple(jobs[i:j] for i, j in zip(ends, ends[1:]))
                audit(((),) + batches + ((),), render)
                cases += 1
    assert cases == 4666

    run = make(render)
    other = make(lambda data: data[1])
    old = run((a,) * 4)
    assert other((a, b, a)) == (b" ", b"/", b" ")
    assert run(()) == () and run((a,))[0] is old[0]
    assert run((a, b, a)) == (b"north south", b"north/south", b"north south")
    assert run((twin,)) == (b"north south",)
    assert run((b,)) == (b"north/south",)
    del run, other
    assert old == (b"north south",) * 4

    missing = broadcast(lambda data: None)
    assert missing((a, a)) == (None, None) and missing((a,)) == (None,)
    print(cases, "ordered partitions passed, plus interleaving and retention")


if __name__ == "__main__":
    main()
