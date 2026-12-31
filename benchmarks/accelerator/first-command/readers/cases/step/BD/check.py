"""Use the standard JSON grammar and validate integer text before conversion."""

from decimal import Decimal
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class IntegerText(str):
    __slots__ = ()


def integer(token, lo, hi):
    if type(token) is not IntegerText:
        raise ValueError("integer required")
    # JSON already rejected redundant leading zeros. Long magnitudes can
    # be rejected without changing the interpreter's digit conversion cap.
    digits = token.removeprefix("-")
    bound = str(-lo if token.startswith("-") else hi)
    if (len(digits), digits) > (len(bound), bound):
        raise ValueError("outside bounds")
    return int(token)


def parse(raw):
    if len(raw) > 128 * 1024:
        raise ValueError("byte limit")
    tree = json.loads(raw.decode("ascii"), parse_int=IntegerText, parse_float=Decimal)
    if type(tree) is not list or len(tree) != 3:
        raise ValueError("job shape")
    state, schedule, ticks = tree
    if type(state) is not list or not 1 <= len(state) <= 16:
        raise ValueError("state size")
    if type(schedule) is not list or not 1 <= len(schedule) <= 16:
        raise ValueError("period")
    d = len(state)
    initial = [integer(x, -1000000, 1000000) for x in state]
    matrices = []
    for matrix in schedule:
        if type(matrix) is not list or len(matrix) != d:
            raise ValueError("matrix height")
        rows = []
        for row in matrix:
            if type(row) is not list or len(row) != d + 1:
                raise ValueError("matrix width")
            rows.append([integer(x, -1000000, 1000000) for x in row])
        matrices.append(rows)
    return [initial, matrices, integer(ticks, 0, 10**15)]


def equal(got, expected):
    assert type(got) is type(expected) and got == expected
    if type(got) is list:
        for actual, wanted in zip(got, expected):
            equal(actual, wanted)
    else:
        assert type(got) is int


def check():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8 and suite == cases()
    assert sum(len(raw) for _, raw, _ in suite) < 3 * 1024**2
    seen = set()
    for i, case in enumerate(suite):
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in seen
        seen.add(label)
        assert type(raw) is bytes and 0 < len(raw) <= 128 * 1024
        if i < 4:
            equal(parse(raw), expected)
            equal(json.loads(raw), expected)
            if label == "edge":
                assert len(raw) == 128 * 1024
            if label == "full":
                assert len(expected[0]) == len(expected[1]) == 16
            continue
        assert expected is None
        try:
            parse(raw)
        except json.JSONDecodeError as error:
            if label == "leading":
                assert raw[error.pos:error.pos + 1] == b"0"
                repaired = raw[:error.pos] + raw[error.pos:].lstrip(b"0")
            else:
                assert label == "truncated" and error.pos == len(raw)
                repaired = raw + b"]"
            equal(parse(repaired), json.loads(repaired))
        except ValueError as error:
            # These two documents are valid JSON with invalid field values.
            decoded = json.loads(raw, parse_int=IntegerText, parse_float=Decimal)
            if label == "wrapped":
                token = decoded[1][0][0][1]
                assert type(token) is IntegerText and len(token) == 65539
                assert token.startswith("-1") and token.endswith("7")
                assert str(error) == "outside bounds"
            else:
                assert label == "fraction" and str(error) == "integer required"
                assert type(decoded[2]) is Decimal and 0 < decoded[2] < 1
        else:
            raise AssertionError(label)
    print("Checks passed")


if __name__ == "__main__":
    check()
