"""Offline differential, replay and interface checks for trial.py."""

from random import Random

from trial import _ops, cases, direct, jump, label, optimized, strong


def validate(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for part in value:
            validate(part, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool, type(None))


def check(job, expected=None):
    answer = direct(job)
    if expected is not None:
        assert answer == expected
    assert strong(job) == optimized(job) == answer
    validate(answer)
    return answer


def work(job, answer):
    kind, start, runs = job
    step, advance = _ops(kind)
    probes = fused = 0

    def counted_step(state, action):
        nonlocal probes
        probes += 1
        return step(state, action)

    def counted_run(state, action, count, out):
        nonlocal fused
        fused += count
        return advance(state, action, count, out)

    assert jump(start, runs, counted_step, counted_run) == answer
    n = sum(count for _, count in runs)
    assert probes <= min(64 * len(runs), n // 12)
    assert probes + fused <= n
    return n, probes, fused, n - probes - fused, len(answer[2])


def boundaries():
    initial = (0, 0, 0, -1)
    check(("dispatch", initial, (((1, 1, 1), 101),)),
          ((-1, -1, 2, 1), 100, b"\x00\x01\x02" * 33 + b"\x00\x01"))
    check(("tank", (20, 0), ((0, 3),)), ((17, 1), 3, b"\x01"))
    check(("tank", (12, 3), ((3, 8193),)), ((12, 3), 73737, b""))
    check(("print", (0, 0), ((8, 3),)), ((-6, 3), 2, b"\xff\x00\xff"))
    for kind, start, action in (("tank", (19, 0), 4),
                                ("print", (-2, 5), 9),
                                ("dispatch", initial, (4, 1, 3))):
        check((kind, start, ()), (start, 0, b""))
        for n in (0, 1, 95, 96, 97, 767, 768, 769, 4097, 8329):
            whole = check((kind, start, ((action, n),)))
            cut = n // 3
            state, total, part = optimized((kind, start, ((action, cut),)))
            last, more, rest = optimized((kind, state, ((action, n - cut),)))
            assert (last, total + more, part + rest) == whole


def varying(seed):
    rand = Random(seed).random

    def pick(n):
        return int(rand() * n)

    for _ in range(12):
        sizes = (0, 2, 95, 96, 128, 420, 811)
        check(("print", (0, 0), tuple((pick(16), n) for n in sizes)))
        check(("tank", (pick(50), pick(8)), tuple((pick(10), n) for n in sizes)))
        jobs = tuple(((1 + pick(60), 1 + pick(60), 1 + pick(60)), n)
                     for n in sizes)
        check(("dispatch", (0, 0, 0, -1), jobs))


def main():
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    boundaries()
    saved = []
    print("seed case actions probes fused skipped output_bytes")
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            validate(job)
            answer = check(job)
            assert max(len(repr(job)), len(repr(answer))) < 2**20
            saved.append((job, answer))
            print(seed, name, *work(job, answer))
        varying(seed)
    for i in range(4):
        assert saved[i][0] != saved[i + 4][0]
    for job, answer in reversed(saved):
        assert optimized(job) == answer == strong(job)
    print("Checks passed.")


if __name__ == "__main__":
    main()
