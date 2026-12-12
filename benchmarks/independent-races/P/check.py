"""Check strict ranks independently and optionally time isolated procedures."""
from argparse import ArgumentParser
from bisect import bisect_right
from itertools import combinations_with_replacement, product
from random import Random
from statistics import median
from time import process_time_ns
from types import GeneratorType

if __package__:
    from .fixtures import _case, _inputs, cases
else:
    from fixtures import _case, _inputs, cases


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def finish(iterator):
    count = 0
    while True:
        try:
            token = next(iterator)
        except StopIteration as result:
            return result.value, count
        require(token is None, "unexpected progress value")
        count += 1


def reflected(left, right):
    """For each left event, count right events strictly after it."""
    return sum(len(right) - bisect_right(right, x) for x in left)


def plain(left, right):
    """Ordinary unchunked merge, retaining the current left boundary."""
    if not left:
        return 0
    start = bisect_right(right, left[0])
    end = bisect_right(right, left[-1], start)
    total = (len(right) - end) * len(left)
    rank, edge = 0, left[0]
    for value in right[start:end]:
        while edge < value:
            rank += 1
            edge = left[rank]
        total += rank
    return total


def verify(case, expected, restart=False):
    name, direct, factories = case
    answer = direct()
    require(type(answer) is int and answer == expected, (name, "direct"))
    require(type(factories) is dict and tuple(factories) == ("sweep", "runs"), name)
    for label, make in factories.items():
        g = make()
        require(type(g) is GeneratorType, label)
        value, steps = finish(g)
        require(type(value) is int and value == expected, (name, label))
        if restart:
            a, b = make(), make()
            require(a is not b and steps > 0, label)
            require(next(a) is None and next(b) is None, label)
            a.close()
            require(finish(b) == (value, steps - 1), (name, "interference"))
            require(finish(make()) == (value, steps), (name, "restart"))


def check(quick):
    width = 2 if quick else 4
    rows = [x for n in range(width + 1)
            for x in combinations_with_replacement((-2, -1, 0, 1), n)]
    for a, b in product(rows, repeat=2):
        verify(_case("tiny", a, b), sum(x < y for x in a for y in b))
    edges = [
        (tuple(range(4096)), (4095,)),
        ((0, 2), (1,) * 4000),
        (tuple(range(0, 1025, 2)), (511, 1023)),
        (tuple(range(0, 40, 2)), (1, 3, 5, 7) + (9,) * 513 + (11, 15, 17)),
    ]
    for n in (191, 192, 193, 255, 256, 257, 511, 512, 513):
        edges.append((tuple(range(n)), tuple(range(n))))
    for a, b in edges:
        verify(_case("boundary", a, b), reflected(a, b))
    seeds = (41327,) if quick else (41327, 123, 91472)
    for seed in seeds:
        group = list(cases(seed))
        require(len(group) == len({case[0] for case in group}) == 3, "case names")
        for spec, (name, a, b) in zip(group, _inputs(seed)):
            require(spec[0] == name and name.startswith("p-"), name)
            require(len(a) + len(b) == len(set(a + b)) == 16384, "event reuse")
            require(list(a) == sorted(a) and list(b) == sorted(b), "chronology")
            expected = reflected(a, b)
            require(plain(a, b) == expected, "plain merge")
            verify(spec, expected, restart=True)
    print(f"{len(rows)**2} tiny products, {len(edges)} boundary cases and "
          f"{len(seeds)*3} full traces passed, including close and restart")


def profile():
    rng = Random(77731)
    print("Median isolated CPU microseconds, seven shuffled rounds after warmup")
    print("trace                plain    direct     sweep      runs")
    for name, a, b in _inputs(41327):
        _, direct, factories = _case(name, a, b)
        calls = [lambda: plain(a, b), direct]
        calls += [lambda fn=fn: finish(fn())[0] for fn in factories.values()]
        expected = reflected(a, b)
        times = [[] for _ in calls]
        order = list(range(len(calls)))
        for repeat in range(8):
            rng.shuffle(order)
            for index in order:
                start = process_time_ns()
                value = calls[index]()
                elapsed = process_time_ns() - start
                require(value == expected, name)
                if repeat:
                    times[index].append(elapsed)
        print(f"{name:16}" + "".join(f"{median(t)/1000:10.1f}" for t in times))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()
    check(args.quick)
    if args.profile:
        profile()
