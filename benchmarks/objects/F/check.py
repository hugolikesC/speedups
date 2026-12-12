"""Independent fixtures for the scenario validator. Run with python3 -B check.py."""

from hashlib import sha256
from string import ascii_lowercase

from validate import digest, validate


def require(condition):
    if not condition:
        raise AssertionError("unexpected result")


def reject(frames, error):
    for fn in (validate, digest):
        try:
            fn(frames)
        except error:
            continue
        raise AssertionError(f"{fn.__name__} accepted invalid input")


def sample(count=60, width=25):
    base = dict.fromkeys(map(str, range(width)))
    frames = [base.copy() for _ in range(count)]
    frames[-1]["0"] = frames[-1].pop("0")  # Only the order changes.
    return frames


def replies():
    frames = sample(width=26)
    frames[0] = {"": None, "z": True, "a": False, '\n"': '\0\b\t\n\f\r\x1f"\\/',
                 "min": -(1 << 63), "max": (1 << 63) - 1,
                 "é": "\u2028\U0010ffff", "e\u0301": "漢"}
    expected = (br'{"":null,"z":true,"a":false,"\n\"":"\u0000\b\t\n\f\r\u001f\"\\/",'
                b'"min":-9223372036854775808,"max":9223372036854775807,'
                + '"é":"\u2028\U0010ffff","e\u0301":"漢"}'.encode())
    before = [list(row.items()) for row in frames]
    data = validate(frames)
    require(type(data) is list and len(data) == 60 and all(type(b) is bytes for b in data))
    require(data[0] == expected)
    for row, raw in zip(frames[1:], data[1:]):
        require(raw == ("{" + ",".join(f'"{k}":null' for k in row) + "}").encode())
    digest(frames)
    require(before == [list(row.items()) for row in frames])
    frames[0].clear()
    require(data[0] == expected)
    reject(frames, ValueError)


def fingerprints():
    # An explicit wire vector checks every tag, both integer limits and byte lengths.
    head = {"": None, "a": True, "b": False, "c": -(1 << 63),
            "d": (1 << 63) - 1, "é": "\0💡"}
    raw = (b"\x00\x06\x00\x00n\x00\x01at\x00\x01bf"
           b"\x00\x01ci\x80" + bytes(7) + b"\x00\x01di\x7f" + b"\xff" * 7
           + b"\x00\x02\xc3\xa9s\x00\x05\x00\xf0\x9f\x92\xa1")
    tail = b"\x00\x1a" + b"".join(b"\x00\x01" + bytes([n]) + b"n" for n in range(97, 123))
    frames = [head] + [dict.fromkeys(ascii_lowercase) for _ in range(59)]
    actual = digest(frames)
    require(type(actual) is str and actual == sha256(b"objects-v1\0" + raw + tail * 59).hexdigest())
    frames[0] = dict(reversed(head.items()))
    reordered = digest(frames)
    require(reordered != actual)
    frames.reverse()
    require(digest(frames) != reordered)
    variants = (False, 0, "0", True, 1, "1", None, "null", "é", "e\u0301")
    values = set()
    for value in variants:
        frames[0]["a"] = value
        values.add(digest(frames))
    require(len(values) == len(variants))
    frames = sample(width=26)
    frames[:2] = [{"x": 0, "y": 1}, {"z": 2}]
    split = digest(frames)
    frames[:2] = [{"x": 0}, {"y": 1, "z": 2}]
    require(digest(frames) != split)


def counts():
    validate(sample())  # 60 frames, 1500 fields, one order-only transition.
    reject(sample(59, 26), ValueError)
    reject(sample(251, 6), ValueError)
    frames = sample()
    del frames[0]["0"]
    reject(frames, ValueError)
    frames = sample(250, 160)
    validate(frames)
    frames[-1]["extra"] = None
    reject(frames, ValueError)
    frames = sample()
    frames[-1] = frames[0].copy()
    frames[-1]["0"] = 1
    reject(frames, ValueError)  # A value change alone does not alter ordered keys.
    frames[-1] = {("key" if k == "0" else k): None for k in frames[0]}
    validate(frames)  # Replacement alone also qualifies.
    frames[0] = {"💡" * 4096: "💡" * 4096}
    frames[1] = dict.fromkeys(map(str, range(400)))
    validate(frames)
    frames[1]["extra"] = None
    reject(frames, ValueError)


def byte_limit():
    frames = sample()
    # Braces, quotes, colon and commas with ASCII keys and empty values.
    overhead = sum(1 + sum(6 + len(k) for k in row) for row in frames)
    limit = 4 * 1024 * 1024
    remaining = limit - 1 - overhead - len("é".encode())
    for row in frames:
        for key in row:
            take = min(3072, remaining)
            row[key] = "\0" * (take // 6) + "a" * (take % 6)
            remaining -= take
    frames[-1]["0"] += "é"
    require(sum(map(len, validate(frames))) == limit - 1)
    frames[-1]["0"] += "a"
    reject(frames, ValueError)  # Exactly 4 MiB, fewer characters than bytes.
    frames[-1]["0"] += "a"
    reject(frames, ValueError)


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected call to an unsupported object")


class Meta(type):
    __eq__ = __hash__ = forbidden


class Text(str, metaclass=Meta):
    __eq__ = __str__ = __repr__ = __len__ = encode = forbidden
    armed = False

    def __hash__(self):
        if self.armed:
            forbidden()
        return str.__hash__(self)


class Number(int, metaclass=Meta):
    __int__ = __index__ = __eq__ = __le__ = __ge__ = __repr__ = forbidden


class Rows(list):
    __iter__ = __len__ = forbidden


class Row(dict):
    items = __iter__ = __len__ = forbidden


def errors():
    frames = sample(width=26)
    for wrong in (None, tuple(frames), iter(frames), Rows(frames)):
        reject(wrong, TypeError)
    text = Text("0")
    bad_record = {text: 1}
    text.armed = True
    for row in ([], Row(frames[0]), {None: None}, {1: "x"}, bad_record):
        frames[1] = row
        reject(frames, TypeError)
    for value in (text, Number(1), 0.0, float("nan"), float("inf"), [], {}, b"", object()):
        frames[1] = {"x": value}
        reject(frames, TypeError)
    for value in (-(1 << 63) - 1, 1 << 63, 1 << 10000):
        frames[1] = {"x": value}
        reject(frames, ValueError)
    for text in ("\ud800", "\udfff", "\ud800\udc00", "a" * 4097):
        for row in ({text: 1}, {"x": text}):
            frames[1] = row
            reject(frames, ValueError)
    frames[1] = {"": ""}
    require(validate(frames)[1] == b'{"":""}')


if __name__ == "__main__":
    replies()
    fingerprints()
    counts()
    byte_limit()
    errors()
    print("OK. Reference bytes, digest framing, limits and rejection checks passed.")
