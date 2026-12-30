"""Untimed specification for stable ordering of whole input lines."""

import json
import re
from operator import itemgetter


def _label(field: bytes) -> str:
    text = field.decode("utf-8", "strict")
    decoder = json.JSONDecoder()
    # raw_decode begins exactly at the quote. Check every intervening byte
    # of punctuation so whitespace is legal only inside the two strings.
    if not text.startswith('["'):
        raise ValueError
    first, pos = decoder.raw_decode(text, 1)
    if not text.startswith(',"', pos):
        raise ValueError
    payload, end = decoder.raw_decode(text, pos + 1)
    if end != len(text) - 1 or not text.endswith("]"):
        raise ValueError
    # JSON permits escaped lone surrogates. Both decoded strings must
    # consist of Unicode scalars, even when the payload is never sorted.
    first.encode("utf-8", "strict")
    payload.encode("utf-8", "strict")
    return first.casefold()


def reference(data: bytes, limit: int | None = None) -> bytes:
    """Check every line, stably sort by integer and folded label, then slice."""
    if type(data) is not bytes:
        raise TypeError("data must be bytes")
    if limit is not None:
        if type(limit) is not int:
            raise TypeError("limit must be an integer or None")
        if limit < 0:
            raise ValueError("negative limit")
    if not data:
        return b""
    if not data.endswith(b"\n"):
        raise ValueError("missing final LF")

    records = []
    for number, line in enumerate(data[:-1].split(b"\n"), 1):
        fields = line.split(b"\t")
        if len(fields) != 3:
            raise ValueError(f"row {number} requires three fields")
        integer, array, identifier = fields
        if not re.fullmatch(rb"0|-?[1-9][0-9]{0,18}", integer):
            raise ValueError(f"row {number} has a noncanonical integer")
        value = int(integer)
        if not -(1 << 63) <= value < (1 << 63):
            raise ValueError(f"row {number} exceeds int64")
        if not re.fullmatch(rb"[\x20-\x7e]{1,40}", identifier):
            raise ValueError(f"row {number} has an invalid identifier")
        try:
            label = _label(array)
        except ValueError:
            raise ValueError(f"row {number} requires a compact JSON string pair") from None
        records.append((value, label, line))
    records.sort(key=itemgetter(0, 1))
    return b"".join(line + b"\n" for _, _, line in records[:limit])


def self_test() -> None:
    if not __debug__:
        raise RuntimeError("enable assertions")
    a = '2\t["Straße","z z"]\tsame\n'.encode()
    b = b'2\t["STRASSE","a"]\tsame\n'
    c = b'2\t["Stra\\u00dfe","\\t\\u000a"]\tother\n'
    low = b'-9223372036854775808\t["",""]\t \n'
    high = b'9223372036854775807\t["",""]\t' + b"~" * 40 + b"\n"
    earlier = b'2\t["Alpha","y"]\tend\n'
    data = high + a + b + earlier + a + c + low
    expected = low + earlier + a + b + a + c + high
    assert reference(b"", None) == reference(data, 0) == b""
    assert reference(data, 4) == low + earlier + a + b
    assert reference(data, None) == reference(data, 10**100) == expected
    escaped = b'0\t["\\ud83c\\udf0d","\\/"]\tA\n'
    literal = '0\t["🌍","/"]\tB\n'.encode()
    assert reference(literal + escaped, 1) == literal

    row = b'0\t["a","b"]\tx\n'
    bad = [b"\n", row[:-1], row + b"\n", row[:-1] + b"\r\n", row + b"x\ty\n"]
    bad += [s + row[1:] for s in (b"", b"00", b"-0", b"+1", b" 1", b"1_0",
                                   b"9223372036854775808", b"-9223372036854775809")]
    bad += [b"0\t" + s + b"\tx\n" for s in (
        b'["a", "b"]', b'["a","b"] ', b'["a"]', b'["a",1]', b'[1,"b"]',
        b'["a","b","c"]', b'["\\ud800","b"]', b'["a","\\udc00"]',
        b'["a\t","b"]', b'["a","b\r"]', b'["\xff","b"]', b'["\\x20","b"]')]
    bad += [row[:-2] + s + b"\n" for s in (b"", b"\x1f", b"\x7f", b"x" * 41)]
    for invalid in bad:
        try:
            reference(row + invalid, 0)
        except ValueError:
            continue
        raise AssertionError("accepted malformed input")
    for limit, error in ((True, TypeError), (1.0, TypeError), (-1, ValueError)):
        try:
            reference(b"", limit)
        except error:
            continue
        raise AssertionError("accepted invalid limit")


if __name__ == "__main__":
    self_test()
    print("Line-order reference checks passed")
