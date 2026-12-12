"""Reversible general-purpose baselines for UTF-8 JSON data.

Raw formats assume that the caller knows the format name, just as for JSON.
No external keys, type schema, frequency counts or dictionary are shared.
Object order, array order, distinct scalar types and signed zero are retained.
The domain is finite JSON trees with string keys and valid Unicode scalars.
Source whitespace, numeric spelling and the spelling of escapes are discarded.

Run this file directly for round trips, UTF-8 sizes and a small timing sample.
"""
import csv
import io
import json
import math
from collections import Counter
from itertools import count


GUIDES = {
    "headers": "JSON object table. First row gives keys, remaining rows give values in that order.",
    "sparse": "JSON object table. First row gives keys, each later row alternates zero-based key indices and values in order.",
    "typed_csv": 'CSV objects, comma-separated with doubled " inside quotes. Row 1 keys, row 2 types (s text, i integer, f float, b 0/1 false/true, n empty null, j JSON), then records.',
    "dictionary": "JSON [dictionary,data]. Expand matching keys and string values in data once using the dictionary.",
}


def _validate(x, active):
    t = type(x)
    if t is list or t is dict:
        if id(x) in active:
            raise ValueError("cyclic input")
        active.add(id(x))
        if t is dict:
            for key, child in x.items():
                if type(key) is not str:
                    raise TypeError("JSON keys must be strings")
                key.encode("utf-8")
                _validate(child, active)
        else:
            for child in x:
                _validate(child, active)
        active.remove(id(x))
    elif t is str:
        x.encode("utf-8")
    elif t is float:
        if not math.isfinite(x):
            raise ValueError("non-finite JSON number")
    elif x is not None and t not in (bool, int):
        raise TypeError("expected a JSON value")


def _json(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def _objects(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def _read(text):
    return json.loads(text, object_pairs_hook=_objects)


def _schema(value):
    if not isinstance(value, list) or not value or not all(type(r) is dict for r in value):
        return None, False
    keys = list(value[0])
    if all(list(r) == keys for r in value):
        return keys, True
    return list(dict.fromkeys(k for row in value for k in row)), False


def _sparse(value, keys):
    index = {k: i for i, k in enumerate(keys)}
    return _json([keys] + [[a for k, v in r.items() for a in (index[k], v)] for r in value])


def _table(data, sparse):
    keys, *rows = data
    if type(keys) is not list or any(type(k) is not str for k in keys) or len(set(keys)) != len(keys):
        raise ValueError("invalid keys")
    out = []
    for row in rows:
        if type(row) is not list:
            raise ValueError("expected row")
        if sparse:
            idx = row[::2]
            if len(row) % 2 or any(type(i) is not int or not 0 <= i < len(keys) for i in idx):
                raise ValueError("invalid sparse row")
            out.append(_objects((keys[i], v) for i, v in zip(idx, row[1::2])))
        elif len(row) == len(keys):
            out.append(dict(zip(keys, row)))
        else:
            raise ValueError("width mismatch")
    return out


_TAGS = {str: "s", int: "i", float: "f", bool: "b", type(None): "n"}


def _tag(value, key):
    t = type(value[0][key])
    if t not in _TAGS or any(type(row[key]) is not t for row in value):
        return "j"
    return _TAGS[t]


def _field(tag, v):
    if tag == "n":
        return ""
    if tag == "b":
        return "1" if v else "0"
    if tag == "j":
        return _json(v)
    return str(v)


def _csv(value, keys):
    """CSV in Excel dialect with explicit types and no terminal record break."""
    tags = [_tag(value, key) for key in keys]
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\r\n")
    limit = csv.field_size_limit()
    for fields in (keys, tags):
        if any("\0" in cell or len(cell) > limit for cell in fields):
            return None
        writer.writerow(fields)
    for row in value:
        fields = [_field(t, v) for t, v in zip(tags, row.values())]
        if any("\0" in cell or len(cell) > limit for cell in fields):
            return None
        writer.writerow(fields)
    return stream.getvalue()[:-2]


def _cell(t, s):
    if t == "n" and not s:
        return None
    if t == "b" and s in ("0", "1"):
        return s == "1"
    if t == "j":
        return _read(s)
    if t == "s":
        return s
    if t == "i":
        return int(s)
    if t == "f":
        return float(s)
    raise ValueError("unknown column type or invalid field")


def _read_csv(text):
    rows = csv.reader(io.StringIO(text, newline=""), strict=True)
    keys, tags = next(rows, []), next(rows, [])
    if not keys or len(keys) != len(tags) or len(set(keys)) != len(keys):
        raise ValueError("invalid CSV header")
    result = []
    for row in rows:
        if len(row) != len(keys):
            raise ValueError("width mismatch")
        result.append({k: _cell(t, s) for k, t, s in zip(keys, tags, row)})
    return result


def _strings(x):
    if type(x) is str:
        yield x
    elif type(x) is list:
        for child in x:
            yield from _strings(child)
    elif type(x) is dict:
        for k, child in x.items():
            yield k
            yield from _strings(child)


def _replace(x, table):
    if type(x) is str:
        return table.get(x, x)
    if type(x) is list:
        return [_replace(v, table) for v in x]
    if type(x) is dict:
        return _objects((table.get(k, k), _replace(v, table)) for k, v in x.items())
    return x


def _dictionary(value):
    """Alias repeated long keys and string values, counting dictionary bytes."""
    freq = Counter(_strings(value))
    # Never reuse a literal present in any key or string value. Aliases
    # apply only to whole strings. Integers are always left untouched.
    aliases = (str(i) for i in count() if str(i) not in freq)
    alias = next(aliases)
    book = {}
    for text, n in freq.most_common():
        if n < 2:
            break
        width = len(_json(text).encode("utf-8"))
        short = len(alias)+2
        # Dictionary entry, colon and a possible comma.
        if n*(width-short) > width+short+2:
            book[alias] = text
            alias = next(aliases)
    if not book:
        return None
    return _json([book, _replace(value, {v: k for k, v in book.items()})])


def _encode(name, value, schema=None):
    if name == "json":
        return _json(value)
    if name == "dictionary":
        return _dictionary(value)
    keys, rectangular = _schema(value) if schema is None else schema
    if name == "headers":
        return _json([keys]+[list(r.values()) for r in value]) if rectangular else None
    if name == "typed_csv":
        return _csv(value, keys) if rectangular and keys else None
    if name == "sparse":
        return _sparse(value, keys) if keys is not None and not rectangular else None
    raise ValueError("unknown baseline")


def encode(name, value):
    """Encode one baseline, returning None when the representation is inapplicable."""
    _validate(value, set())
    return _encode(name, value)


def variants(value, guides=False):
    """Return raw reversible strings, optionally adding one-line format guides."""
    _validate(value, set())
    out = {"json": _json(value)}
    schema = _schema(value)
    for name, guide in GUIDES.items():
        text = _encode(name, value, schema)
        if text is not None:
            out[name] = (guide+"\n" if guides else "")+text
    return out


def recover(name, text):
    """Decode the canonical raw or guided representation for this baseline."""
    if name in GUIDES:
        text = text.removeprefix(GUIDES[name]+"\n")
    if name == "json":
        out = _read(text)
    elif name in ("headers", "sparse"):
        out = _table(_read(text), name == "sparse")
    elif name == "typed_csv":
        out = _read_csv(text)
    elif name == "dictionary":
        book, data = _read(text)
        if not isinstance(book, dict) or any(type(v) is not str for v in book.values()):
            raise ValueError("invalid string dictionary")
        out = _replace(data, book)
    else:
        raise ValueError("unknown baseline")
    _validate(out, set())
    return out


def _same(a, b):
    """Strict equality, including object order, float bits and bool vs int."""
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return list(a) == list(b) and all(_same(a[k], b[k]) for k in a)
    if type(a) is list:
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if type(a) is float:
        return a.hex() == b.hex()
    return a == b


def _check(value):
    original = _json(value)
    raw = variants(value)
    guided = variants(value, guides=True)
    if raw.keys() != guided.keys() or raw["json"] != original:
        raise AssertionError("inconsistent format selection")
    checked = 0
    for name, text in raw.items():
        if encode(name, value) != text:
            raise AssertionError(("inconsistent encoder", name))
        for version in (text, guided[name]):
            copy = recover(name, version)
            if not _same(value, copy):
                raise AssertionError(("round trip", name, value, copy))
            checked += 1
    if _json(value) != original:
        raise AssertionError("encoder mutated input")
    return checked


def self_test():
    """Check both import modes, all fixture shapes and adversarial cells."""
    if __package__:
        from . import samples
    else:
        import samples
    tested = 0
    for scale in (1, 2):
        values = samples.cases(scale)
        if not _same(values, samples.cases(scale)):
            raise AssertionError("unstable fixtures")
        tested += sum(_check(value) for value in values.values())
    edge = [None, False, True, 0, -5, 10**39, -0.0, 5e-324, 1.23e99,
            "", "0", "1", "\r", "\n", "\r\n", 'a,"b"\nc', "\0", "🙂",
            "\u2028\u2029", "a\u0308", "ä", [], {}, [None], {"null": ""}]
    for cell in edge:
        tested += _check(cell)
        tested += _check([{"": cell}])
        tested += _check([{'x,\n"': cell, "": False}, {'x,\n"': [], "": True}])
    for rows in ([{}, {}], [{}, {"x": None}, {}],
                 [{"x": 1, "y": 2}, {"y": 2, "x": 1}],
                 [{"0": "1", "1": "0", "long field name": "long field name"}]*8):
        tested += _check(rows)
    cyclic = []
    cyclic.append(cyclic)
    for value in (cyclic, {1: "a"}, float("nan"), float("inf"), ("x",), "\ud800"):
        try:
            variants(value)
        except (TypeError, ValueError):
            continue
        raise AssertionError("non-JSON input accepted")
    return tested


def _report():
    from statistics import median
    from timeit import repeat
    if __package__:
        from . import samples
    else:
        import samples
    print("strict round trips", self_test())
    values = samples.cases()
    names = ["json", *GUIDES]
    print("UTF-8 bytes excluding format name, '-' inapplicable")
    print("case", *names)
    for case, value in values.items():
        sizes = {n: len(t.encode("utf-8")) for n, t in variants(value).items()}
        print(case, *(sizes.get(n, "-") for n in names))

    # Compare both the checked public codecs and the raw stdlib JSON floor.
    # The floor assumes the input meets the domain, skips validation and
    # does not reject duplicate fields on decode.
    print("telemetry, median microseconds per record set, 5 batches of 30")
    print("format encode_to_bytes decode_from_bytes")
    value = values["telemetry"]
    def micros(fn):
        return round(median(repeat(fn, number=30, repeat=5))*1e6/30, 2)
    raw = _json(value).encode("utf-8")
    print("stdlib_json", micros(lambda: _json(value).encode("utf-8")),
          micros(lambda: json.loads(raw.decode("utf-8"))))
    for name, text in variants(value).items():
        data = text.encode("utf-8")
        print(name, micros(lambda: encode(name, value).encode("utf-8")),
              micros(lambda: recover(name, data.decode("utf-8"))))


if __name__ == "__main__":
    _report()
