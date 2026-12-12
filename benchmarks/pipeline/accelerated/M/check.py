"""Compare complete immutable replies against Python's literal JSON encoding."""

import json
from itertools import product

from stream import cases


def _reference(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def _verify(names, frames, factory):
    expected = [_reference(names, values) for values in frames]
    forward, reverse = factory(names), factory(names)
    retained = []
    for i, values in enumerate(frames):
        reply = forward.encode(values)
        assert type(reply) is bytes and reply == expected[i], i
        retained.append(reply)

        other = reverse.encode(frames[-1 - i])
        assert type(other) is bytes and other == expected[-1 - i], i
        again = forward.encode(tuple(list(values)))
        assert type(again) is bytes and again == expected[i], i

    fresh = factory(names)
    assert all(fresh.encode(v) == want for v, want in zip(frames, expected))
    assert retained == expected
    return sum(map(len, retained))


def _check_case(key, sample):
    assert type(sample) is tuple and len(sample) == 3
    names, frames, factory = sample
    assert type(names) is tuple and 4 <= len(names) <= 800
    assert all(type(s) is str and len(s) <= 2048 for s in names)
    assert len(set(names)) == len(names) and callable(factory)
    assert type(frames) is list and 40 <= len(frames) <= 200
    assert 1000 <= len(names) * len(frames) <= 30000
    kinds = set()
    for values in frames:
        assert type(values) is tuple and len(values) == len(names)
        for value in values:
            kinds.add(type(value))
            if type(value) is int:
                assert -(10**18) <= value <= 10**18
            else:
                assert value is None or (type(value) is str and len(value) <= 2048)

    total = _verify(names, frames, factory)
    assert total < 4 * 1024 * 1024
    repeats = changes = 0
    for before, after in zip(frames, frames[1:]):
        repeats += before == after
        changes += sum(a != b for a, b in zip(before, after))
    comparisons = len(names) * (len(frames) - 1)
    if key == "difference-spectrum":
        assert kinds == {int} and changes > 9 * comparisons // 10
    else:
        assert kinds == {int, str, type(None)} and repeats >= 30
    print(f"{key}  {total} bytes  {changes}/{comparisons} changed  {repeats} repeated")


def _edges(dense, mixed):
    # The last two labels differ as Python strings but have the same JSON
    # escapes. Only a comparison of the complete raw reply preserves both.
    names = (
        "%s", '%(x)d "quoted"', "%%", "µ\n\\\t\x00", "", "\ud800",
        "%" * 2048, "π", "\U0001f321", "\ud83c\udf21",
    )
    assert len(set(names)) == len(names)
    assert json.dumps(names[-1]) == json.dumps(names[-2])
    numbers = (-(10**18), 0, 1, -1, 10**18, 99, -10, 12, -3, 4)
    _verify(names, [numbers, numbers[::-1], numbers], dense)
    special = ('"\\\n', "☃" * 2048, None, "null", "1", -1, "\udfff", "", 0, "\0")
    sequence = [(v, *numbers[1:]) for v in (1, "1", None, "null", 1)]
    _verify(names, [numbers, *sequence, special, (None,) * len(names), special, numbers], mixed)

    # Exercise every four-channel combination of lookalike tokens.
    tiny = list(product((None, "null", -1, "-1", 0, "0"), repeat=4))
    _verify(names[:4], tiny, mixed)

    for width in (4, 800):
        tags = tuple(f"port {n:03d}%" for n in reversed(range(width)))
        first = tuple(range(width))
        second = (*first[:-1], -10**18)
        for factory in (dense, mixed):
            _verify(tags, [first, first, second, first], factory)


def main():
    for seed in (1, 2):
        streams = cases(seed)
        assert type(streams) is dict and set(streams) == {"difference-spectrum", "plate-temperature"}
        print(f"seed {seed}")
        for key, sample in streams.items():
            _check_case(key, sample)
        assert streams == cases(seed)
    _edges(streams["difference-spectrum"][2], streams["plate-temperature"][2])
    print("edge cases passed")


if __name__ == "__main__":
    main()
