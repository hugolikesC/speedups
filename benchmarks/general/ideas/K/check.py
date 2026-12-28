"""Independent finite checks for the consecutive-job handoff."""
from itertools import product

from experiment import direct, examples, prepare, trial


def copy_bytes(x):
    return bytes(bytearray(x))


def exhaustive():
    # Repetitions, empty outputs, two versions, both policies, wrong hints.
    def encode(source, version):
        return version + source if source else b""

    alphabet = (b"", b"cat", b"car")
    sequences = [s for n in range(3) for s in product(alphabet, repeat=n)]
    count = 0
    for old in sequences:
        prior = prepare(encode, b"v1", old)
        for row in sequences:
            new = tuple(map(copy_bytes, row))
            slots = [None, *product(range(-1, len(old) + 1), repeat=len(new))]
            for rev, compare, hints in product((b"v1", b"v2"), (False, True), slots):
                out = prepare(encode, rev, new, prior, slots=hints, compare=compare)
                expected = tuple(rev + x if x else b"" for x in new)
                assert out[:3] == (encode, rev, new)
                assert type(out[3]) is tuple and all(type(x) is bytes for x in out[3])
                assert out[3] == expected
                count += 1
        assert prior[3] == direct(encode, b"v1", old)
    print(count, "small transitions OK")


def boundaries():
    visits = []

    def render(page, version):
        visits.append(page)
        if page == b"invalid":
            raise ValueError("bad page")
        return page + version

    rev = b"version 1"
    pages = (b"a" * 16, b"b" * 16, b"c" * 16)
    first = prepare(render, rev, pages)
    assert visits == list(pages)
    visits.clear()
    assert prepare(render, copy_bytes(rev), pages, first) is first
    assert not visits

    # Duplicate a valid hint, use one equal copy, then lie about a changed source.
    new = (pages[2], pages[2], copy_bytes(pages[0]), b"d" * 16)
    hints = (2, 2, 0, 1)
    moved = prepare(render, rev, new, first, slots=hints)
    assert moved[3] == tuple(x + rev for x in new)
    assert visits == [new[-1]]
    assert prepare(render, rev, new, first, slots=(0,))[3] == moved[3]
    visits.clear()

    # The same source tuple and a one-byte change in the options.
    changed = prepare(render, b"version 2", pages, first)
    assert visits == list(pages)
    assert changed[3] == tuple(x + b"version 2" for x in pages)

    def other(page, version):
        return version + page

    assert prepare(other, rev, pages, first)[3] == tuple(rev + x for x in pages)
    try:
        prepare(render, rev, (pages[0], b"invalid"), first)
    except ValueError:
        pass
    else:
        raise AssertionError("stale source reused")
    assert first[3] == tuple(x + rev for x in pages)
    assert prepare(render, rev, pages, first) is first
    print("Version, builder, duplicate, stale hint and exception checks OK")


def workloads():
    for name, build, jobs in examples():
        outputs, direct_stats = trial(build, jobs, "direct")
        assert direct_stats["calls"] == sum(len(row) for _, row, _ in jobs)
        for mode in ("whole", "index", "aligned", "carry", "identity"):
            got, stats = trial(build, jobs, mode)
            assert got == outputs
            assert stats["calls"] <= direct_stats["calls"]
            _, cold = trial(build, jobs[:1], mode)
            assert cold["calls"] == len(jobs[0][1])
            assert cold["snapshots"] == 1 and not cold["probes"] and not cold["indexed"]
        print(name, "complete output and cold counts OK")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    exhaustive()
    boundaries()
    workloads()
