"""Check source fidelity independently and fingerprint the generated UTF-8 streams."""
from __future__ import annotations

import argparse
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import documents


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def check_tables(lines, rows):
    table, index = 0, 0
    blocks = groupby(lines, lambda line: line.startswith("|") and line.endswith("|"))
    for present, group in blocks:
        if not present:
            continue
        table += 1
        header, rule, *data = group
        require(set(rule) <= set("|-: ") and data, "missing table data")
        labels = [v.strip() for v in header.split("|")[1:-1]]
        names = []
        for i, label in enumerate(labels):
            occurrence = labels[:i+1].count(label)
            names.append(label if occurrence == 1 else f"{label} ({occurrence})")
        for ordinal, line in enumerate(data, 1):
            cells = [v.strip() for v in line.split("|")[1:-1]]
            row = rows[index]
            require(list(row) == ["path", "table", "row", *names], "columns")
            require(list(row.values())[1:] == [table, ordinal, *cells], "cells")
            index += 1
    require(table and index == len(rows), "table count")


def check_file(family, raw, rows):
    lines = raw.split(b"\n")
    if raw.endswith(b"\n"):
        lines.pop()
    if family == "pages":
        page, = rows
        require(tuple(page) == ("path", "title", "bytes", "lines", "markdown"), "page fields")
        require(page["markdown"].encode() == raw and page["bytes"] == len(raw), "page bytes")
        require(page["lines"] == len(lines) and lines[0] == b"# " + page["title"].encode(),
                "page metadata")
    elif family == "passages":
        parts = raw.splitlines(keepends=True)
        cursor = 0
        for row in rows:
            require(tuple(row) == ("path", "first", "last", "body"), "passage fields")
            stop, body = row["last"], row["body"].encode()
            require(row["first"] == cursor + 1 <= stop <= len(parts), "line span")
            require(body == b"".join(parts[cursor:stop]) and len(body) <= 1024, "passage bytes")
            require(stop == len(parts) or len(body) + len(parts[stop]) > 1024, "short passage")
            cursor = stop
        require(cursor == len(parts), "truncated document")
    elif family == "lines":
        expected = [(i, s) for i, s in enumerate(lines, 1) if s.decode().strip()]
        require(all(tuple(r) == ("path", "line", "text") for r in rows), "line fields")
        require([(r["line"], r["text"].encode()) for r in rows] == expected, "line index")
    elif family == "tables":
        check_tables([s.decode() for s in lines], rows)
    else:
        raise AssertionError(family)


def fingerprint(rows):
    total = 0
    h = sha256()
    for row in rows:
        require(type(row) is dict, "record type")
        for key, value in row.items():
            require(type(key) is str and (type(value) is str or
                    (type(value) is int and -(2**63) <= value < 2**63)), "scalar type")
        blob = json.dumps(row, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf-8")
        require(list(json.loads(blob).items()) == list(row.items()), "JSON round trip")
        h.update(len(blob).to_bytes(8, "big"))
        h.update(blob)
        total += len(blob)
    require(100 * 1024 <= total <= 2 * 1024 * 1024, "stream budget")
    return total, h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, help="trusted local source root")
    args = parser.parse_args()
    root = (args.checkout or HERE.parents[3]).resolve(strict=True)
    samples = documents.build(root) if args.checkout else documents.cases()
    pins = documents.PINS
    require(len({f for _, f, _ in pins}) == len({h for _, _, h in pins}) == len(pins),
            "repeated source")
    require(list(samples) == list(dict.fromkeys("documents-" + k for k, _, _ in pins)),
            "scenario names")
    for name, rows in samples.items():
        require(type(rows) is list and rows, "empty stream")
        family = name.removeprefix("documents-")
        expected = [(path, h) for k, path, h in pins if k == family]
        observed = groupby(rows, key=lambda row: row["path"])
        for (path, h), (actual, group) in zip(expected, observed, strict=True):
            require(actual == path, "source order")
            raw = (root / path).read_bytes()
            require(sha256(raw).hexdigest() == h, "source hash")
            check_file(family, raw, list(group))
        print(name, len(rows), *fingerprint(rows))

    _, path, pin = pins[0]
    try:
        documents._read(root, path, ("0" if pin[0] != "0" else "1") + pin[1:])
    except ValueError:
        pass
    else:
        raise AssertionError("incorrect source pin was accepted")


if __name__ == "__main__":
    main()
