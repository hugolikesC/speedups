"""Reference decoding, structural validation and isolation of each failure."""

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def _signed(value):
    return type(value) is int and -1000000 <= value <= 1000000


def _valid(document):
    if type(document) is not list or len(document) != 3:
        return False
    state, matrices, ticks = document
    if type(state) is not list or not 1 <= len(state) <= 16 or not all(map(_signed, state)):
        return False
    if type(matrices) is not list or not 1 <= len(matrices) <= 16:
        return False
    d = len(state)
    for matrix in matrices:
        if type(matrix) is not list or len(matrix) != d:
            return False
        for row in matrix:
            if type(row) is not list or len(row) != d + 1 or not all(map(_signed, row)):
                return False
    return type(ticks) is int and 0 <= ticks <= 10**15


def check():
    documents = cases()
    assert type(documents) is tuple and len(documents) == 8
    seen = set()
    size = 0
    for index, record in enumerate(documents):
        assert type(record) is tuple and len(record) == 3
        name, raw, expected = record
        assert type(name) is str and re.fullmatch("[a-z]+", name) and name not in seen
        seen.add(name)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) <= 128 * 1024
        size += len(raw)
        if name in ("full", "padded"):
            assert len(raw) == 128 * 1024
        if index < 4:
            decoded = json.loads(raw)
            assert _valid(decoded) and _valid(expected) and decoded == expected
            if name == "full":
                assert len(decoded[0]) == len(decoded[1]) == 16
            continue

        assert expected is None
        try:
            decoded = json.loads(raw)
        except json.JSONDecodeError:
            assert name in ("doubled", "extended", "padded")
            # Only the redundant zero prefix needs to be removed.
            fixed, count = re.subn(rb"(?<![0-9])0+(?=[0-9])", b"", raw)
            assert count == 1 and _valid(json.loads(fixed))
        else:
            assert name == "overflow" and not _valid(decoded)
            assert decoded[0] == [-(10**512)]
            assert _valid([[-1000000], decoded[1], decoded[2]])
    assert size < 3 * 1024 * 1024
    assert documents[0][2] == documents[1][2]


if __name__ == "__main__":
    check()
