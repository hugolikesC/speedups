"""Measure complete translation including prechecks and any general fallback."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import keyword
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from screen import check, readers, model, examples, NAMES, read, valid_shape
from speedups._conditional import _RESERVED

GROUPS = ("initial", "transfer")
LABELS = ("Original", *NAMES)
BLOCKS = 9


def translate(reader, source, params):
    if type(source) is not str or type(params) is not dict:
        raise TypeError("expected a plain expression string and parameter dictionary")
    if not 1 <= len(source) <= 1024 or not source.isascii():
        raise ValueError("use at most 1024 ASCII characters")
    if any(not (ch.isalnum() or ch in "_ ()+-*/") for ch in source):
        raise ValueError("unexpected character in sum")
    if not 1 <= len(params) <= 64:
        raise ValueError("expected 1 to 64 parameters")
    for key, value in params.items():
        if type(key) is not str or type(value) is not int:
            raise TypeError("use plain parameter names and integer values")
        if (not 1 <= len(key) <= 1024 or not key.isascii() or not key[0].isalpha()
                or not key.isidentifier() or keyword.iskeyword(key) or key == "x" or key in _RESERVED):
            raise ValueError("invalid parameter name")
        if abs(value) > 10**15:
            raise ValueError("parameter exceeds 10**15 in magnitude")
    if "n" not in params or params["n"] < 0:
        raise ValueError("missing or negative n")
    result = reader(source.strip(" "), params)
    return read(source, params) if result is None else result


def cases():
    for j, key in enumerate(NAMES):
        app = model.load("forms", key)
        seed = 134405+j
        for n in (8, 200000, 10**15):
            params = app.generate(seed, n)
            assert app.typed(params) == read(app.SOURCE, params)
            yield ("initial", key, n), app.SOURCE, params
    for j, key in enumerate(NAMES):
        for i, (_, text, params) in enumerate(examples(key, 209451+j)):
            if i < 6:
                yield ("transfer", key, i), text, params


def plan(turn):
    items = list(cases())
    assert len(items) == 216
    indices = list(range(len(items)))
    Random(81642).shuffle(indices)
    for index in indices if turn == 1 else indices[::-1]:
        identifier, text, params = items[index]
        rand = Random(478311+index)
        order = []
        for _ in range(BLOCKS):
            block = list(LABELS)
            rand.shuffle(block)
            order.extend(block)
        if turn == 2:
            order.reverse()
        want = read(text, params)
        raw = json.dumps([text, params, want], separators=(",", ":"), sort_keys=True).encode("ascii")
        yield [index, *identifier, sha256(raw).hexdigest()], text, params, want, order


def record(turn, dest):
    n, valid, failures, _ = check()
    assert (n, valid, failures) == (3645, 1838, {}), (n, valid, failures)
    methods = readers()
    meta = dict(python=platform.python_version(), system=platform.system(), machine=platform.machine(),
                turn=turn, methods=LABELS, blocks=BLOCKS)
    with dest.open("x", encoding="ascii") as file:
        print(json.dumps(meta), file=file)
        for spec, text, params, want, order in plan(turn):
            original = params.copy()
            times = []
            for k in order:
                if k == "Original":
                    start = perf_counter_ns()
                    result = read(text, params)
                else:
                    candidate = methods[k]
                    start = perf_counter_ns()
                    result = translate(candidate, text, params)
                times.append(perf_counter_ns()-start)
                assert result == want and valid_shape(result) and params == original, (k, spec, result, want)
            print(json.dumps([spec, times], separators=(",", ":")), file=file, flush=True)
    print("Recorded", turn)


def replay(turn):
    path = HERE / "measurements" / f"read-{turn}.jsonl"
    lines = path.read_bytes().splitlines()
    head = json.loads(lines[0])
    assert head["python"].startswith("3.13." if turn == 1 else "3.15.")
    assert head["system"] == "Darwin" and head["machine"] == "arm64"
    assert head["turn"] == turn and head["blocks"] == BLOCKS and tuple(head["methods"]) == LABELS
    rows = {}
    for line, case in zip(lines[1:], plan(turn), strict=True):
        spec, times = json.loads(line)
        expected, text, params, want, order = case
        assert spec == expected and len(times) == len(order)
        assert all(type(t) is int and t > 0 for t in times)
        rows[tuple(spec[1:4])] = {k: median(t for t, item in zip(times, order) if item == k) for k in LABELS}
    assert len(rows) == 216
    return rows


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("--turn", type=int, choices=(1, 2), required=True)
    p.add_argument("--dest", required=True, type=Path)
    args = p.parse_args()
    record(args.turn, args.dest)
