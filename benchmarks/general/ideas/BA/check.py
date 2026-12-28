"""Small independent checks of ordering, single evaluation and the call bound."""

from itertools import product

from experiment import Shared


def check_frame(engine, bits, groups, saved):
    required, seen = set(), set()

    def check(p):
        assert p not in seen
        seen.add(p)
        return bits & (1 << p) == 0

    engine.start(check)
    for ids in groups:
        result = engine.ask(ids)
        expected = []
        for u in ids:
            rule = engine.rules[u]
            expected.append(not any(bits & (1 << p) for p in rule))
            for p in rule:
                required.add(p)
                if bits & (1 << p):
                    break
        assert type(result) is tuple and all(type(x) is bool for x in result)
        assert list(result) == expected
        saved.append((result, expected))
        b, h = len(required), engine.stride
        assert len(seen) <= b + ((b + h - 1) // h if h else 0)
        if not h:
            assert seen <= required
    return len(required), len(seen)


def exhaustive():
    choices = ((), (0,), (1,), (0, 1), (1, 0))
    for rules in product(choices, repeat=2):
        for a, b in product(range(4), repeat=2):
            for stride in (0, 1, 4):
                index = Shared(rules, stride)
                saved = []
                check_frame(index, a, ((), (0,), (1,), (0, 1, 0)), saved)
                check_frame(index, b, ((1,), (0,), (), (1, 0)), saved)
                del index
                assert all(list(value) == expected for value, expected in saved)


def stress():
    # Distinct private pairs attain the default bound with stale predictions.
    pairs = tuple((i, i + 64) for i in range(9))
    index = Shared(pairs)
    saved = []
    groups = tuple((i,) for i in range(9))
    assert check_frame(index, 511 << 64, groups, saved) == (18, 18)
    assert check_frame(index, 511, groups, saved) == (9, 12)

    # The probe budget is shared by every request on one input.
    # One common early failure must not permit a fresh gamble for every user.
    overlap = tuple((0, i + 1) for i in range(16))
    index = Shared(overlap)
    groups = tuple((i,) for i in range(16))
    check_frame(index, (1 << 17) - 2, groups, saved)
    assert check_frame(index, 1, groups, saved) == (1, 2)

    rules = ((), tuple(range(90)), (90, 2, 88), (128, 63, 0, 80))
    groups = ((), (1, 2, 1), (0, 3), (2, 3, 1, 0))
    index = Shared(rules)
    for bits in (1 << 89, 1 << 89, 1 << 88, 1 << 128, 0, 5, 0):
        check_frame(index, bits, groups, saved)
    del index
    assert all(list(value) == expected for value, expected in saved)


if __name__ == "__main__":
    exhaustive()
    stress()
    print("All ordering, lifetime, uniqueness and budget checks passed.")
