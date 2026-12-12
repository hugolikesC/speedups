"""Standalone tests using generated snapshots and a separate ASCII JSON writer."""
import sys
from copy import deepcopy
from random import Random

from audit import validate, validate_workload


def _quote(text):
    # Work in UTF-16 units, including unpaired surrogates.
    escapes = {8: r"\b", 9: r"\t", 10: r"\n", 12: r"\f", 13: r"\r",
               34: r'\"', 92: r"\\"}
    raw = text.encode("utf-16-be", "surrogatepass")
    parts = []
    for hi, lo in zip(raw[::2], raw[1::2]):
        u = 256 * hi + lo
        if u in escapes:
            parts.append(escapes[u])
        elif 32 <= u <= 126:
            parts.append(chr(u))
        else:
            parts.append("\\u%04x" % u)
    return '"' + "".join(parts) + '"'


def _encode(x):
    if x is None:
        return "null"
    if type(x) is bool:
        return "true" if x else "false"
    if type(x) is int:
        return str(x)
    if type(x) is str:
        return _quote(x)
    if type(x) is list:
        return "[" + ",".join(_encode(v) for v in x) + "]"
    return "{" + ",".join(_quote(k) + ":" + _encode(v) for k, v in x.items()) + "}"


def _structure(x):
    if type(x) is dict:
        return dict, tuple((_structure(k), _structure(v)) for k, v in x.items())
    if type(x) in (list, tuple):
        return type(x), tuple(map(_structure, x))
    return type(x), x


def _accept(stream):
    original = _structure(stream)
    expected = []
    for table, values in stream:
        pairs = [[name, values[n]] for name, n in sorted(table.items())]
        expected.append((_encode(pairs) + "\n").encode("ascii"))
    answers = validate(stream)
    assert type(answers) is list and answers == expected
    assert all(type(x) is bytes and x.endswith(b"\n") and x.count(b"\n") == 1 for x in answers)
    assert _structure(stream) == original
    return answers


def _reject(stream, error=ValueError, check=validate):
    try:
        check(stream)
    except error:
        return
    raise AssertionError("invalid stream accepted")


def _wrap(value, count):
    for i in range(count):
        value = [value] if i % 2 == 0 else {"child": value}
    return value


def examples():
    assert _accept([]) == []
    assert _accept([({}, {})]) == [b"[]\n"]
    scalar, pair = "\U0001f600", "\ud83d\ude00"
    stream = [({scalar: 2, "\ue000": 1, pair: 0}, {0: 0, 1: 1, 2: 2})]
    assert _accept(stream) == [
        br'[["\ud83d\ude00",0],["\ue000",1],["\ud83d\ude00",2]]' + b"\n"
    ]
    assert _accept([({"x": 1}, {1: "\ud800/\n\x7f"})]) == [
        br'[["x","\ud800/\n\u007f"]]' + b"\n"
    ]
    # Distinct Python representations can have identical ASCII wire bytes.
    _accept([({"a": 3}, {3: {scalar: pair}}), ({}, {}), ({"b": 3}, {3: {pair: scalar}})])
    huge = 1 << 20000
    collision = huge + sys.hash_info.modulus
    assert hash(huge) == hash(collision)
    shared = [{pair: -10**18, scalar: 10**18}, False, 0, None, True]
    table = {"\udfff": huge, "": collision, "x": huge}
    values = {collision: _wrap([], 31), huge: [shared, shared]}
    answers = _accept([(table, values), ({}, {}), ({"renamed": huge}, deepcopy(values))])
    assert answers[0] != answers[2]
    shared.clear()
    assert b"false,0,null,true" in answers[0] and b"false,0,null,true" in answers[2]
    _accept([({"x": 0}, {0: _wrap("leaf", 32)})])
    _accept([({}, {0: True})])  # A different stream starts with no version history.


def negatives():
    class Number(int):
        pass

    class Name(str):
        pass

    class Array(list):
        pass

    class Object(dict):
        pass

    class Pair(tuple):
        pass

    for bad in (None, (), iter(()), Array()):
        _reject(bad, TypeError)
    for bad in ([{}, {}], Pair(({}, {})), (Object(), {}), ({}, Object()), ([], {}), ({}, [])):
        _reject([bad], TypeError)
    for bad in ((), ({},), ({}, {}, {})):
        _reject([bad])
    for key in (False, 1, None, b"a", Name("a")):
        _reject([({key: 0}, {0: None})], TypeError)
        _reject([({}, {0: [{"inner": {key: 0}}]})], TypeError)
    for version in (False, True, 1.0, None, "1", Number(1)):
        _reject([({"a": version}, {0: False, 1: True})], TypeError)
        _reject([({}, {version: 1})], TypeError)
    _reject([({"a": -1}, {})])
    _reject([({}, {-1: 1})])
    _reject([({"a": 1}, {1: None}), ({"a": 1}, {})])
    for bad in (0.0, float("nan"), float("inf"), b"", (), set(), Number(1),
                Name("t"), Array(), Object(), [1.5]):
        _reject([({}, {7: {"unused": [bad]}})], TypeError)
    for bad in (10**18 + 1, -10**18 - 1, _wrap(0, 33), _wrap({}, 32)):
        _reject([({}, {7: bad})])
    cycle = []
    cycle.append({"self": cycle})
    _reject([({}, {1: cycle})])
    short = [0]
    _reject([({}, {1: short, 2: _wrap(short, 32)})])
    for old, new in ((False, 0), (1, True), (None, "null"), ([1, 2], [2, 1]),
                     ([{"z": 1, "a": 2}], [{"a": 2, "z": 1}])):
        _reject([({"old": 7}, {7: old}), ({}, {}), ({"new": 7}, {7: new})])
        _reject([({}, {7: old}), ({}, {7: new})])


def generated(seed):
    rng = Random(seed)
    alphabet = "".join(map(chr, range(256))) + "\u2028\u2029\ud800\udfff\U0010ffff"
    names = ["", "x", "X", "e\u0301", "é", alphabet, "\x00", "\udfff", "\\", '"', "\n"]
    pool = [None, False, True, 0, -42, "", alphabet, {"b": [0, None], "a": "é"}]
    stream = []
    for _ in range(20):
        labels = rng.sample(names, rng.randrange(len(names) + 1))
        table = {label: rng.randrange(len(pool)) for label in labels}
        values = {i: deepcopy(value) for i, value in enumerate(pool)
                  if i in table.values() or rng.randrange(2)}
        stream.append((table, values))
    _accept(stream)


def sized(frames, names, total):
    # Each empty-payload line has 12 bytes per four-character name plus two.
    padding = total - frames * (12 * names + 2)
    assert padding >= 0
    stream = [({f"n{i:03d}": 0 for i in range(names)}, {0: ""}) for _ in range(frames)]
    stream[0][0]["n000"] = 1
    stream[0][1][1] = "x" * padding
    return stream


def limits():
    for frames, names, total in ((12, 30, 61440), (36, 300, 1468006)):
        answers = validate_workload(sized(frames, names, total))
        assert len(answers) == frames and sum(map(len, answers)) == total
    for frames, names in ((11, 30), (37, 30), (12, 29), (12, 301)):
        _reject(sized(frames, names, 100000), check=validate_workload)
    for total in (61439, 1468007):
        _reject(sized(12, 30, total), check=validate_workload)


if __name__ == "__main__":
    examples()
    negatives()
    for seed in (1, 2):
        generated(seed)
    limits()
    print("Snapshot, version, ordering, wire bytes and workload limits passed")
