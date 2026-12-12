"""Compare a checked flat object writer with compact UTF-8 JSON."""

import argparse
import importlib.machinery
import importlib.util
import json
from pathlib import Path


LOW, HIGH = -(2**63), 2**63 - 1


def records():
    yield {}
    yield {"": None, "quote\"": True, "\\": False, "/": 0}
    # Decimal carries, digit-pair boundaries and base-10,000 groups.
    yield {str(i): i for i in range(-101, 102)}
    for power in (10**i for i in range(2, 19)):
        values = (sign * (power + d) for sign in (-1, 1) for d in (-1, 0, 1))
        yield {str(v): v for v in values}
    yield {"low": LOW, "high": HIGH, "groups": -9000000010000000009}

    # All controls, both JSON delimiters, and nearby plain characters.
    special = ''.join(map(chr, range(32))) + ' !"#/[\\]\x7f'
    for size in range(1, 33):
        for offset in range(size):
            before, after = 'a' * offset, 'z' * (size - offset - 1)
            yield {before + c + after: after + c + before for c in special}

    # Short and long text in all internal character widths, including
    # sequences that straddle eight-byte windows in the UTF-8 representation.
    for c in ('é', '\u07ff', '\u0800', '漢', '\ud7ff', '\ue000', '\uffff',
              '\U00010000', '\U0010ffff', 'e\u0301', '👩\u200d🔬'):
        for size in range(1, 26):
            text = c * size
            yield {text: text + '\0', 'a' * size + c: '\n' + text + '\\'}
    # Exercise all Unicode scalars in both long text and 16-character fields.
    for start in range(0, 0x110000, 4096):
        text = ''.join(chr(i) for i in range(start, start + 4096) if not 0xd800 <= i <= 0xdfff)
        yield {"page": start, "text": text}
        yield {str(i): text[i:i+16] for i in range(0, len(text), 16)}

    # A single minimum signed integer and its punctuation consume 25 bytes
    # beyond the key. Immediately append another field to each boundary case.
    for cap in (2048, 4096, 8192, 32768):
        for delta in range(-3, 4):
            key = "k" * (cap - 25 + delta)
            yield {key: LOW}
            yield {key: LOW, "": HIGH}
    yield {"padding": "\0" * 32768, "log": ('漢a\\\t' + 'x' * 61) * 4096}
    yield {f"part-{i}": i - 1024 for i in range(2049)}

    # The same dict evolves in place, including key deletion and reinsertion.
    row = {"n": None, "x": 0, "y": "old"}
    for v in (False, 0, 1, True, None, "1", "line\nbreak", HIGH, LOW):
        row["x"] = v
        first = next(iter(row))
        row[first] = row.pop(first)
        yield row
    row.clear()
    yield row


def failures():
    class Count(int):
        pass

    class Text(str):
        pass

    class Table(dict):
        pass

    yield Table(), TypeError
    yield [], TypeError
    prefix = {"header": "prefix\0" * 1024}
    for bad in (1.5, b"x", [1], {"x": 1}, Count(1), Text("x")):
        yield {**prefix, "value": bad}, TypeError
    for bad in (True, 0, None, Text("key")):
        yield {**prefix, bad: "value"}, TypeError
    for bad in (HIGH + 1, LOW - 1, 2**1000, -(2**1000)):
        yield {**prefix, "value": bad}, ValueError
    for mark in ("\ud800", "\udfff", "\ud800\udc00"):
        for text in (mark, "😀" + mark, "a" * 15 + mark, "a" * 16 + mark, mark + "漢" * 40):
            yield {**prefix, text: "value"}, ValueError
            yield {**prefix, "value": text}, ValueError


def exercise(make):
    first, second = make(), make()
    held = []
    for i, row in enumerate(records(), 1):
        old = tuple(row.items())
        actual = first.encode(row)
        if len(old) != len(row) or any(
                a is not k or b is not v for (a, b), (k, v) in zip(old, row.items())):
            raise AssertionError(("input changed", i))
        expected = json.dumps(row, ensure_ascii=False, allow_nan=False,
                              separators=(",", ":")).encode("utf-8")
        if type(actual) is not bytes or actual != expected:
            raise AssertionError(("wrong bytes", i))
        if i % 31 == 0 or len(row) <= 3:
            held.append((actual, expected))
        if i % 37 == 0:
            first.clear()
            first, second = second, first
    for j, (bad, error) in enumerate(failures(), 1):
        try:
            first.encode(bad)
        except error:
            pass
        else:
            raise AssertionError(("accepted invalid input", j))
        if first.encode({"ok": True}) != b'{"ok":true}':
            raise AssertionError(("failed recovery", j))
    first.clear()
    second.clear()
    del first, second
    if any(actual != expected for actual, expected in held):
        raise AssertionError("a retained reply changed")
    return i, j, len(held)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path, help="trusted _fastobjects extension path")
    path = parser.parse_args().library.resolve(strict=True)
    spec = importlib.util.spec_from_file_location("_fastobjects", path)
    if spec is None or not isinstance(spec.loader, importlib.machinery.ExtensionFileLoader):
        parser.error("expected an extension for this CPython interpreter")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    valid, rejected, held = exercise(module.make)
    print(f"Verified {valid} records, {rejected} rejections with recovery and {held} held replies.")


if __name__ == "__main__":
    main()
