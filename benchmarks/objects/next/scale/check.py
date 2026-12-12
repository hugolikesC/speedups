"""Check lengths, plain types, input order, exact bytes and the frozen digest."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scale import cases


DIGEST = "0a405bafdd24d732c9f8b5244125f6f61eec3e6801b202f72c4e7e2cd0582328"
SPECIAL = re.compile(r'[\x00-\x1f"\\]')


def require(test, reason):
    if not test:
        raise AssertionError(reason)


def design():
    for target in (8, 16, 32):
        yield f"clean-{target}", 272
    yield "frequent-short", 260
    yield "utf8-short", 260
    yield "unicode-keys", 288
    for target in (256, 2048, 65536):
        for form in ("clean", "early", "late", "frequent", "utf8"):
            yield f"{form}-{target}", 32 if target == 65536 else 129
    yield "many-small", 128
    yield "mixed-scalars", 128
    yield "many-long", 64


def shape(name, i, row, result):
    label = (name, i)
    if name == "unicode-keys":
        require(len(row) == 1, label)
        key, value = next(iter(row.items()))
        require(len(key) == len(value) == i % 24 + 1 and
                not key.isascii() and not value.isascii(), label)
        return
    if name.startswith("many-") or name == "mixed-scalars":
        count = {"many-small": i + 1, "many-long": 57 + i % 16, "mixed-scalars": 40}[name]
        require(list(row) == [f"k{j:03d}" for j in range(count)], label)
        if name == "mixed-scalars":
            require(set(map(type, row.values())) == {int, bool, str, type(None)}
                    and -(1 << 63) in row.values() and (1 << 63) - 1 in row.values(), label)
        else:
            length = 3 if name == "many-small" else 256
            require(all(v.isascii() and len(v) == length for v in row.values()), label)
        return

    require(list(row) == ["s"], label)
    text = row["s"]
    kind, group = name.split("-")
    if group == "short":
        n = i % 65
    elif int(group) <= 32:
        n = int(group) - 8 + i % 17
    elif group == "65536":
        n = 65455 + 3 * i
    else:
        n = int(group) - 96 + i
    require(len(text.encode("utf-8")) == n, label)
    if kind == "utf8":
        require(n < 4 or not text.isascii(), label)
    else:
        require(text.isascii(), label)
    marks = [m.start() for m in SPECIAL.finditer(text)]
    positions = {"early": [0], "late": [n-1], "frequent": range(0, n, 8)}
    require(marks == list(positions.get(kind, ())) and len(result) == n + 8 + len(marks), label)


def verify(streams, libraries=False):
    if libraries:
        import orjson
        import ujson
    table = list(design())
    require(type(streams) is dict and list(streams) == [k for k, _ in table], "stream order")
    seen = set()
    sizes = {}
    digest = sha256()
    for name, count in table:
        rows = streams[name]
        require(type(rows) is list and len(rows) == count, name)
        digest.update(name.encode("ascii") + b"\0" + count.to_bytes(8, "big"))
        size = 0
        for i, row in enumerate(rows):
            require(type(row) is dict and id(row) not in seen, (name, i, "row alias"))
            seen.add(id(row))
            for key, value in row.items():
                require(type(key) is str and (value is None or type(value) in (bool, str)
                        or type(value) is int and -(1 << 63) <= value < (1 << 63)),
                        (name, i, "type or range"))
            result = json.dumps(row, ensure_ascii=False, allow_nan=False,
                                separators=(",", ":")).encode("utf-8")
            shape(name, i, row, result)
            if libraries:
                first = orjson.dumps(row)
                second = ujson.dumps(row, ensure_ascii=False,
                                     escape_forward_slashes=False).encode("utf-8")
                require(first == result, (name, i, "orjson"))
                require(second == result, (name, i, "ujson"))
            digest.update(result)
            size += len(result)
        sizes[name] = size
    require(len(seen) == 3394 and sum(sizes.values()) == 13_576_792 < 14 * 2**20, "totals")
    require(digest.hexdigest() == DIGEST, "record digest")
    if libraries:
        print("Compatible with orjson", orjson.__version__, "and ujson", ujson.__version__)
    return sizes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--libraries", action="store_true", help="also check installed orjson and ujson")
    args = parser.parse_args()
    sizes = verify(cases(), args.libraries)
    print("stream           records       bytes")
    for name, count in design():
        print(f"{name:17} {count:6} {sizes[name]:11}")
    print("SHA-256", DIGEST)
