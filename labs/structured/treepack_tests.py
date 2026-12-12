"""Run python3 -B treepack_tests.py for deterministic tests and byte counts."""
import json
import random

if __package__:
    from .treepack import encode, decode, guide, project
else:
    from treepack import encode, decode, guide, project


def _json(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _nodes(x):
    if isinstance(x, list):
        return 1 + sum(_nodes(v) for v in x)
    if isinstance(x, dict):
        return 1 + sum(_nodes(v) for v in x.values())
    return 1


def _reject(wire, cap=10000):
    try:
        decode(wire, max_values=cap)
    except ValueError:
        return
    raise AssertionError("a malformed or over-limit packet was accepted")


def _check(value):
    baseline = _json(value)
    packed = encode(value)
    wire = _json(packed)
    assert _json(value) == baseline
    assert _json(encode(value)) == wire
    if not (isinstance(value, dict) and list(value) == ["~"]):
        assert len(wire) <= len(baseline)
    size = _nodes(value)
    # Serialize between the halves. Equality of Python values would miss
    # distinctions such as object order, False vs 0 and -0.0 vs 0.0.
    parsed = json.loads(wire)
    assert _json(decode(parsed)) == baseline
    assert _json(decode(parsed, max_values=size)) == baseline
    _reject(parsed, size-1)
    assert len(guide(parsed).splitlines()) == 1
    return len(baseline), len(wire)


def _examples():
    records = [
        {"ticket": 10000+i, "status": "open", "customer": {
            "region": ["west", "north", "south"][i % 3],
            "flags": [True, False, -0.0, 0.0]},
         "events": [{"event_number": j, "message": "record accepted",
                     "result": {"ok": True, "detail": None}}
                    for j in range(i % 6)]}
        for i in range(96)
    ]
    optional = [
        {"row": i, "metadata": {"long_field_name": "sample"}}
        if i % 3 == 0 else {"row": i, "metadata": None}
        if i % 3 == 1 else {"row": i}
        for i in range(120)
    ]
    identical = [[{"column": j, "category": "same"} for j in range(24)]
                 for _ in range(40)]
    return [("nested", records), ("optional", optional), ("repeated", identical)]


def _random_value(rng, depth):
    atom = rng.choice([None, False, True, -0.0, 0.0, 0, 1, 1.0,
                       rng.randrange(-100, 100), "", "☀", "é", "~",
                       "@", "!", "=", "*", "|", "+"])
    if depth <= 0 or rng.randrange(4) == 0:
        return atom
    shape = rng.randrange(4)
    if shape == 0:
        return [_random_value(rng, depth-1) for _ in range(rng.randrange(5))]
    if shape == 1:
        keys = rng.sample(["~", "", "⚑", "a", "b", "0"], rng.randrange(4))
        return {k: _random_value(rng, depth-1) for k in keys}
    if shape == 2:
        return [_random_value(rng, depth-1)] * rng.randrange(1, 7)
    return [{"i": j, "x": _random_value(rng, depth-1)}
            for j in range(rng.randrange(1, 5))]


def _walk(value, path):
    """Reference query on ordinary, fully expanded JSON."""
    if not path:
        return value
    key = path[0]
    if key is None:
        if not isinstance(value, list):
            raise TypeError
        return [_walk(x, path[1:]) for x in value]
    if not isinstance(value, dict):
        raise TypeError
    return _walk(value[key], path[1:])


def _common_paths(values):
    """Find traversable nonempty paths without inspecting a packed value."""
    if not values:
        return
    if all(type(v) is dict for v in values):
        for key in values[0]:
            if all(key in v for v in values):
                yield (key,)
                for sub in _common_paths([v[key] for v in values]):
                    yield (key,) + sub
    elif all(type(v) is list for v in values):
        yield (None,)
        for sub in _common_paths([x for v in values for x in v]):
            yield (None,) + sub


def _query_tests():
    records, optional, repeated = [v for _, v in _examples()]
    for value, path in [
        (records, ()), (records, (None, "ticket")),
        (records, (None, "events", None, "event_number")),
        (records, (None, "events", None, "result", "detail")),
        (records, (None, "customer", "region")),
        (records, (None, "customer", "flags", None)),
        (optional, (None, "row")),
        (repeated, (None, None, "column")),
        ({"~": []}, ("~", None, "anything")),
        ([{"*": None}], (None, "*")), ([], (None, None)),
        ({"x": [[{"y": 1}], [], [{"y": -0.0}]]}, ("x", None, None, "y")),
        ({"a": []}, ("a", None, "missing")),
    ]:
        wire = json.loads(_json(encode(value)))
        answer = _walk(value, path)
        size = _nodes(answer)
        assert _json(project(wire, path)) == _json(answer)
        assert _json(project(wire, list(path), max_values=size)) == _json(answer)
        try:
            project(wire, path, max_values=size-1)
        except ValueError:
            pass
        else:
            raise AssertionError("output bound was ignored")
    for value, path, error in [
        (optional, (None, "metadata"), KeyError),
        (records, (None, "events", None, "unknown"), KeyError),
        (records, ("ticket",), TypeError),
        (records, (None, "ticket", None), TypeError),
        (records, (None, "customer", None), TypeError),
        (records, (None, "customer", "region", "extra"), TypeError),
        (records, ("ticket", 0), TypeError),
        (records, "ticket", TypeError),
        ({"x": None}, ("x", "missing"), TypeError),
        ({"a": 0}, ("other",), KeyError),
    ]:
        try:
            project(encode(value), path)
        except error:
            pass
        else:
            raise AssertionError("expected query error")
    # The unselected sibling represents one million values. Its node count
    # cannot fit under the supplied budget. The projection still succeeds.
    wide = {"~": {"key": 3, "other": ["@", 1000000, False]}}
    assert project(wide, ("key",), max_values=1) == 3
    _reject(wide, 1)
    escaped = {"~": ["@", 2, ["!", [{"a": False}, {"a": -0.0}]]]}
    assert _json(project(escaped, (None, "a"))) == b"[false,-0.0]"


def benchmark():
    """Wall times for in-memory queries on pre-encoded synthetic values."""
    from statistics import median
    from timeit import repeat

    def measure(fn):
        return 1e6*median(repeat(fn, number=30, repeat=7))/30

    value = _examples()[0][1]
    wire = json.loads(_json(encode(value)))
    queries = [
        ((None, "ticket"), lambda rows: [r["ticket"] for r in rows]),
        ((None, "events", None, "event_number"),
         lambda rows: [[e["event_number"] for e in r["events"]] for r in rows]),
    ]
    print("Median microseconds per call across 7 samples of 30, 96 synthetic rows")
    print("Compact bytes", len(_json(value)), "->", len(_json(wire)))
    print("encode %.2f  decode %.2f" % (measure(lambda: encode(value)),
                                      measure(lambda: decode(wire))))
    for path, select in queries:
        assert _json(project(wire, path)) == _json(select(decode(wire)))
        expand = measure(lambda: select(decode(wire)))
        direct = measure(lambda: project(wire, path))
        plain = measure(lambda: select(value))
        print(path, "expanded %.2f  projected %.2f  already-decoded %.2f" %
              (expand, direct, plain))


def run_tests():
    """Exercise roundtrips, the six tags, invalid counts, and expansion limits."""
    if not __debug__:
        raise RuntimeError("run with Python assertions enabled")
    for x in [None, True, False, 0, -1, 1.0, -0.0, 0.0, 2**100, 1e-300,
              "🌲", "line\nbreak", {}, [], {"~": ["@", 3, True]},
              {"~": {"~": 2}}, {"~": None}, {"~": [], "extra": "field"},
              [True, False, 0, 1, 1.0, -0.0, 0.0, None]*15,
              [{"x": 1, "y": False}, {"y": False, "x": 1}]*20,
              [{"a": 0.0}, {"a": -0.0}, {"a": False}, {"a": 0}]*10,
              [[], [], [1], [], {}, None]*15, list(range(199, -2, -1))]:
        _check(x)
    for tag in "!@+=*|":
        xs = [tag, "abc", "def"]
        _check({"~": xs})
        assert decode({"~": ["@", 3, ["!", xs]]}) == xs
    for name, value in _examples():
        raw, wire = _check(value)
        assert wire * 2 < raw, name
    assert decode({"~": ["@", 3, ["+", 42, 0]]}) == [42, 42, 42]
    _check([2**100 + j*2**80 for j in range(30)])
    packet = {"~": ["@", 3, ["*", {"k": ["@", 2, ["+", 1, 1]]}]]}
    decoded = decode(packet, max_values=13)
    assert decoded == [{"k": [1, 2]}]*3
    decoded[0]["k"][0] = 42
    assert decoded[1]["k"][0] == 1
    _reject(packet, 12)
    for bad in [
        [], ["!"], ["!", []], ["!", "x"], ["@", 2], ["@", -1, 0],
        ["@", True, 0], ["@", 1.5, 0], ["@", [1, 1], True],
        ["@", [False], True], ["@", [-1], 0], ["@", 2, [0]],
        ["@", 2, ["@", [1], 0]], ["@", 2, ["@", [0, 2], [1]]],
        ["+", 1.0, 1], ["+", 1, False], ["=", [], [0]], ["=", [True], [-1]],
        ["=", [{}], [0]], ["=", [3], [False]], ["=", [1], []],
        ["|", [0], True, False], ["@", 2, ["|", [0, 2], 1, 2]],
        ["@", 2, ["|", [0, 0], 1, 2]], ["*", 1, 2], ["@", 0, ["*", 1]],
        ["@", 2**80, 0], ["@", 1000000, True],
        ["@", 100, ["*", ["@", 1000, {}]]],
    ]:
        _reject({"~": bad})
    _reject(None, -1)
    _reject(None, True)
    _query_tests()
    rng = random.Random(20261212)
    for _ in range(350):
        value = _random_value(rng, 3)
        _check(value)
        wire = json.loads(_json(encode(value)))
        for path in _common_paths([value]):
            expected = _walk(value, path)
            selected = project(wire, path, max_values=_nodes(expected))
            assert _json(selected) == _json(expected)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", action="store_true",
                        help="measure in-memory encode, decode and projection")
    args = parser.parse_args()
    run_tests()
    print("treepack tests passed")
    for name, value in _examples():
        raw, wire = _check(value)
        print(name, raw, "->", wire, "UTF-8 bytes")
    if args.bench:
        benchmark()
