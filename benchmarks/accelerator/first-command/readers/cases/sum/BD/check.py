"""Compare valid answers and distinguish grammar errors from schema errors."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class LongInteger(str):
    """An integer token kept as text to avoid the runtime digit limit."""


class Fraction(str):
    """A noninteger token kept as text to avoid rounding."""


def integer(token):
    return LongInteger(token) if len(token.removeprefix("-")) > 7 else int(token)


def unique(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def violations(tables):
    assert type(tables) is dict and tables.keys() == {"red", "blue"}
    errors = []
    for name, rows in tables.items():
        assert type(name) is str
        assert type(rows) is list and len(rows) <= 16384
        for row in rows:
            assert type(row) is list and len(row) == 4
            for value in row:
                if type(value) is LongInteger:
                    digits = value.removeprefix("-")
                    assert digits.isdigit() and digits[0] != "0" and len(digits) > 7
                    errors.append("overflow")
                elif type(value) is Fraction:
                    assert "." in value
                    errors.append("decimal")
                else:
                    assert type(value) is int and abs(value) <= 1_000_000
    return errors


def check():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    labels = set()
    payload = 0
    for i, fixture in enumerate(suite):
        assert type(fixture) is tuple and len(fixture) == 3
        label, raw, expected = fixture
        assert type(label) is str and label.isascii() and label.islower() and label.isalpha()
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and len(raw) <= 8 * 1024**2
        payload += len(raw)
        if i < 4:
            decoded = json.loads(raw, object_pairs_hook=unique)
            assert not violations(decoded) and not violations(expected)
            assert decoded == expected
            continue

        assert expected is None
        try:
            parsed = json.loads(raw, object_pairs_hook=unique, parse_int=integer, parse_float=Fraction)
        except json.JSONDecodeError:
            if label == "padded":
                sign = raw.index(b"-")
                end = raw.index(b",", sign)
                assert raw[sign + 1:end] == b"0" * 8193
                fixed = raw[:sign] + b"-0" + raw[end:]
                assert json.loads(fixed) == {"blue": [], "red": [[1, 0, 2, 3]]}
            else:
                assert label == "truncated" and raw[:-1] + b"]}" == suite[3][1]
        else:
            assert label in ("overflow", "decimal")
            assert violations(parsed) == [label]
            if label == "overflow":
                assert parsed["red"][0][0] == "1" + "0" * 65536 + "42"
            else:
                assert parsed["blue"][0][2] == "17." + "0" * 32768
    assert labels == {"empty", "bounds", "spaced", "full", "overflow", "padded", "decimal", "truncated"}
    assert len(suite[3][2]["blue"]) == 16384
    assert payload < 3 * 1024**2


if __name__ == "__main__":
    check()
