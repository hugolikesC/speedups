"""Read each document with the standard JSON decoder and check its shape."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def exact_integer(token):
    # Let the JSON decoder recognize the token. Convert in small pieces so
    # the interpreter's decimal digit limit cannot mask a schema violation.
    digits = token.removeprefix("-")
    value = 0
    for i in range(0, len(digits), 16):
        block = digits[i:i+16]
        value = value * 10**len(block) + int(block)
    return -value if token.startswith("-") else value


def schema(document):
    if type(document) is not list or len(document) != 3:
        return "document"
    state, schedule, ticks = document
    if type(state) is not list or not 1 <= len(state) <= 16:
        return "state"
    if type(schedule) is not list or not 1 <= len(schedule) <= 16:
        return "schedule"
    d = len(state)
    for value in state:
        if type(value) is not int or abs(value) > 1000000:
            return "state entry"
    for matrix in schedule:
        if type(matrix) is not list or len(matrix) != d:
            return "matrix"
        for row in matrix:
            if type(row) is not list or len(row) != d + 1:
                return "row width"
            if any(type(v) is not int or abs(v) > 1000000 for v in row):
                return "matrix entry"
    if type(ticks) is not int or not 0 <= ticks <= 10**15:
        return "tick count"
    return None


def main():
    samples = cases()
    assert type(samples) is tuple and len(samples) == 8 and samples == cases()
    labels = set()
    total = 0
    for i, sample in enumerate(samples):
        assert type(sample) is tuple and len(sample) == 3
        label, raw, expected = sample
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in labels
        labels.add(label)
        assert type(raw) is bytes and 0 < len(raw) <= 128 * 1024
        total += len(raw)
        assert (expected is None) == (i >= 4)
        if label in ("padded", "unfinished"):
            try:
                json.loads(raw)
            except json.JSONDecodeError:
                repaired = raw.replace(b"-00", b"-0") if label == "padded" else raw + b"]"
                assert schema(json.loads(repaired)) is None
                continue
            raise AssertionError(label)
        if label == "overflow":
            decoded = json.loads(raw, parse_int=exact_integer)
            assert decoded[2] == 10**8192 and schema(decoded) == "tick count"
            continue
        decoded = json.loads(raw)
        if label == "shortrow":
            assert schema(decoded) == "row width" and decoded[1][-1][-1] == [0, 0]
            decoded[1][-1][-1].append(0)
            assert schema(decoded) is None
            continue
        assert schema(decoded) is None and schema(expected) is None
        assert decoded == expected
        state, schedule, ticks = decoded
        if label == "tiny":
            assert decoded == [[0], [[[0, 0]]], 0]
        elif label == "signed":
            assert raw.count(b"-0") == 18 and ticks == 0 and len(schedule) == 16
            assert schedule[0] == [[0, 1000000]] and schedule[-1] == [[0, -1000000]]
        elif label == "ceiling":
            assert len(raw) == 131072 and len(schedule) == 16 and state == [0, 0]
            assert all(not any(row) for matrix in schedule for row in matrix)
        else:
            assert label == "sparse" and len(state) == len(schedule) == 16
            assert ticks == 10**15
            assert all(row.count(0) == 16 for matrix in schedule for row in matrix)
    assert total < 3 * 1024 * 1024
    assert labels == {"tiny", "signed", "ceiling", "sparse", "shortrow",
                      "padded", "unfinished", "overflow"}
    print("Verified four complete inputs and four rejections.")


if __name__ == "__main__":
    main()
