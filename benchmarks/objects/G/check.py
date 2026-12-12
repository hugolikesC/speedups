"""Standalone self-test for the object writer audit. No candidate is needed."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


ESCAPES = {'"': '\\"', '\\': '\\\\', '\b': '\\b', '\f': '\\f',
           '\n': '\\n', '\r': '\\r', '\t': '\\t'}


def quote(text):
    pieces = ['"']
    for c in text:
        if c in ESCAPES:
            pieces.append(ESCAPES[c])
        elif ord(c) < 32:
            pieces.append(f"\\u{ord(c):04x}")
        elif 0xd800 <= ord(c) <= 0xdfff:
            raise ValueError
        else:
            pieces.append(c)
    pieces.append('"')
    return "".join(pieces)


def fields(record):
    if type(record) is not dict:
        raise TypeError
    for k, v in record.items():
        if type(k) is not str:
            raise TypeError
        if type(v) is int:
            if not -9223372036854775808 <= v <= 9223372036854775807:
                raise ValueError
        elif v is not None and type(v) is not str and type(v) is not bool:
            raise TypeError
        yield k, type(v), v


class Manual:
    """Independent encoder with no JSON library or saved state."""

    def encode(self, record):
        out = []
        for k, t, v in fields(record):
            if t is str:
                text = quote(v)
            elif t is int:
                text = str(v)
            elif t is bool:
                text = "true" if v else "false"
            else:
                text = "null"
            out.append(quote(k) + ":" + text)
        return ("{" + ",".join(out) + "}").encode("utf-8")

    def clear(self):
        pass


class Cached:
    """A compliant writer that discards its one saved frame on every error."""

    def __init__(self):
        self.clear()

    def clear(self):
        self.frame = self.reply = None

    def encode(self, record):
        try:
            frame = tuple(fields(record))
            if frame != self.frame:
                self.reply = json.dumps(record, ensure_ascii=False, allow_nan=False,
                                        separators=(",", ":")).encode("utf-8")
                self.frame = frame
            return self.reply
        except (TypeError, ValueError):
            self.clear()
            raise


def examples(audit):
    writer = Manual()
    for row, expected in (
        ({}, b'{}'),
        ({"": None}, b'{"":null}'),
        ({"z": True, "a": 0}, b'{"z":true,"a":0}'),
        ({'"\n': '\x00\b\f\r\t\x1f\\/'}, b'{"\\"\\n":"\\u0000\\b\\f\\r\\t\\u001f\\\\/"}'),
        ({"\x7f": "\x7f\x80\u2028\u2029"}, b'{"\x7f":"\x7f\xc2\x80\xe2\x80\xa8\xe2\x80\xa9"}'),
        ({"\U00010000": "\U0010ffff"}, b'{"\xf0\x90\x80\x80":"\xf4\x8f\xbf\xbf"}'),
        ({"l": -2**63, "h": 2**63-1}, b'{"l":-9223372036854775808,"h":9223372036854775807}'),
    ):
        require(writer.encode(row) == expected == audit.reference(row), "literal bytes")


def coverage(audit):
    # Take snapshots before advancing each generator that recycles its input.
    rows = [d.copy() for d in audit._tour()]
    wire = list(map(Manual().encode, rows))
    edges = list(zip(wire, wire[1:]))
    require(len(set(wire)) == 41 and wire[0] == wire[-1], "tour states")
    require(len(set(edges)) == len(edges) == 41**2, "directed edges")
    changes = [0] * 4
    widths = 0
    for a, b, (old, new) in zip(rows, rows[1:], edges):
        widths += len(a) != len(b)
        if a == b and old != new:
            order = tuple(a) != tuple(b)
            types = any(type(a[k]) is not type(b[k]) for k in a)
            changes[order + 2*types] += 1
    require(widths == 592 and changes == [0, 32, 104, 96], "equality traps")

    stream = audit._rotations()
    pairs = [set() for _ in range(3)]
    edits = []
    for dense in stream:
        before = list(dense.items())
        twin = next(stream)
        require(dense is twin and len(twin) == len(before) == 31, "rotation length")
        changed = []
        for j, ((k, v), (k2, v2)) in enumerate(zip(before, twin.items())):
            require(k == k2, "sparse edit changed key order")
            token, other = (type(v), v), (type(v2), v2)
            pairs[0].add((j, k))
            pairs[1].add((j, token))
            pairs[2].add((k, token))
            if token != other:
                changed.append((j, k, token, other))
        require(len(changed) == 1, "sparse edit count")
        edits.extend(changed)
    require(all(len(p) == 31**2 for p in pairs), "dense pair coverage")
    require(len(edits) == 31 and all(len(set(x)) == 31 for x in zip(*edits)), "sparse coverage")

    numbers = {d["n"] for d in audit._numbers()}
    require((min(numbers), max(numbers), len(numbers)) == (-2**63, 2**63-1, 170), "integers")
    require({chr(i) for i in range(128)} <= {k for d in audit._text() for k in d}, "ASCII")
    require(max(map(len, audit._widths())) == 1025, "width")
    for seed in (1, 2):
        trace = [audit.reference(d) for d in audit._churn(seed)]
        require(len(trace) == 80 and trace == list(map(audit.reference, audit._churn(seed))),
                "deterministic churn")


def bug(encode):
    """Give a deliberate fault Manual's remaining methods."""
    return type("Fault", (Manual,), {"encode": encode})


def faults(count_refs):
    fixed = Manual()
    yield lambda: fixed, "factory reused a writer"
    yield type("BadClear", (Manual,), {"clear": lambda self: False}), "clear must return None"
    encode = Manual.encode

    class Reply(bytes):
        pass

    yield bug(lambda s, r: Reply(encode(s, r))), "empty expected plain bytes"
    yield bug(lambda s, r: bytearray(encode(s, r))), "empty expected plain bytes"
    yield bug(lambda s, r: encode(s, r) + b"\n"), "empty byte 2"
    yield bug(lambda s, r: encode(s, dict(sorted(r.items())))), "insertion order byte"
    yield bug(lambda s, r: encode(s, r).replace(b"\\n", b"\n")), "embedded newline byte"
    yield bug(lambda s, r: encode(s, r).replace(b"\x7f", b"\\u007f")), "DEL byte"
    yield bug(lambda s, r: encode(s, r).decode().encode("ascii", "backslashreplace")), "UTF-8 byte"

    def mutate(s, r):
        answer = encode(s, r)
        if r:
            k = next(iter(r))
            r[k] = r.pop(k)
        return answer

    yield bug(mutate), "insertion order changed the caller's dictionary"

    def stale(key):
        def attempt(s, r):
            marker = key(r)
            if getattr(s, "last", None) != marker:
                s.reply = encode(s, r)
                s.last = marker
            return s.reply
        return bug(attempt)

    yield stale(lambda r: (id(r), len(r))), "equal booleans and integers byte"
    yield stale(dict.copy), "equal booleans and integers byte"
    yield stale(lambda r: frozenset(fields(r))), "pure reorder byte"

    def poison(s, r):
        try:
            value = encode(s, r)
        except ValueError:
            s.failed = True
            raise
        return b"{}" if getattr(s, "failed", False) else value

    yield bug(poison), "recovery after rejection byte"

    class SharedFailure(Manual):
        failed = False

        def encode(self, r):
            try:
                reply = encode(self, r)
            except ValueError:
                SharedFailure.failed = True
                raise
            return b"{}" if SharedFailure.failed else reply

    yield SharedFailure, "sibling after rejection byte"

    def half_commit(s, r):
        try:
            result = encode(s, r)
        except (TypeError, ValueError):
            s.partial = type(r) is dict and id(r) == getattr(s, "previous", None) and len(r) == 5
            raise
        s.previous = id(r)
        return b"{}" if getattr(s, "partial", False) else result

    yield bug(half_commit), "mixed key retry byte"

    def accept_surrogates(s, r):
        return json.dumps(r, ensure_ascii=False, separators=(",", ":")).encode("utf8", "surrogatepass")

    yield bug(accept_surrogates), "sibling rejection missing ValueError"

    def accept_pair(s, r):
        if type(r) is dict and any(type(k) is str and k == "\ud800\udc00" for k in r):
            return b"{}"
        return encode(s, r)

    yield bug(accept_pair), "missing ValueError"

    def touch(s, r, which):
        if type(r) is dict:
            for k, v in r.items():
                if which == "key":
                    hash(k)
                elif which == "value":
                    _ = v == v
                elif isinstance(v, int):
                    try:
                        int(v)
                    except AssertionError:
                        pass
        return encode(s, r)

    yield bug(lambda s, r: touch(s, r, "key")), "dispatched hash"
    yield bug(lambda s, r: touch(s, r, "value")), "dispatched comparison"
    yield bug(lambda s, r: touch(s, r, "cast")), "dispatched conversion"

    def mutate_bad(s, r):
        if type(r) is dict:
            for value in r.values():
                if type(value) is list:
                    value.clear()
        return encode(s, r)

    yield bug(mutate_bad), "changed a list"

    def narrow(s, r):
        for _, t, v in fields(r):
            if t is int and abs(v) > 10**18:
                raise ValueError
        return encode(s, r)

    yield bug(narrow), "signed limits rejected a valid record"

    def wide(s, r):
        if type(r) is dict and any(type(v) is int and v == 2**63 for v in r.values()):
            raise OverflowError
        return encode(s, r)

    yield bug(wide), "expected ValueError, got OverflowError"

    def accept(s, r, which):
        if which == "record" and isinstance(r, dict) and type(r) is not dict:
            return b"{}"
        if type(r) is dict:
            if which == "value" and any(type(v) is float for v in r.values()):
                return b"{}"
            if which == "key" and any(type(k) is not str for k in r):
                return b"{}"
        return encode(s, r)

    for which in ("record", "key", "value"):
        yield bug(lambda s, r, mode=which: accept(s, r, mode)), "missing TypeError"

    def cap(s, r, mode):
        reply = encode(s, r)
        if mode == "text" and any(len(k) > 4096 for k in r):
            raise ValueError
        if mode == "width" and len(r) > 400:
            raise ValueError
        return reply

    for mode in ("width", "text"):
        yield bug(lambda s, r, mode=mode: cap(s, r, mode)), f"{mode} frame "

    def truncate(s, r):
        reply = encode(s, r)
        if any(type(v) is str and "\0" in v and not v.isascii() for v in r.values()):
            return reply.split(b"\\u0000", 1)[0]
        return reply

    yield bug(truncate), "text frame "

    def leak(s, r, kind):
        reply = encode(s, r)
        s.held = r if kind == 0 else tuple(r.items()) if kind == 1 else reply
        return reply

    if count_refs:
        for kind, cause in enumerate(("retained a caller dict", "clear retained keys or values",
                                      "clear retained a reply")):
            yield bug(lambda s, r, kind=kind: leak(s, r, kind)), cause

        def leak_bad(s, r):
            try:
                return encode(s, r)
            except TypeError:
                if type(r) is dict:
                    s.held = tuple(r.values())
                raise

        yield bug(leak_bad), "clear retained keys or values"


def main():
    spec = spec_from_file_location("object_audit", Path(__file__).with_name("audit.py"))
    audit = module_from_spec(spec)
    spec.loader.exec_module(audit)
    examples(audit)
    coverage(audit)
    counts = audit.exercise(Manual)
    require(counts == audit.exercise(Cached), "control results differ")
    require(all(type(n) is int for n in counts.values()), "non-integer counts")
    refs = audit._can_count()
    require(counts == dict(replies=2781 if refs else 2773, rejected=309 if refs else 306,
                           clears=47 if refs else 43, reference_checks=18 if refs else 0),
            f"unexpected counts {counts}")
    failures = 0
    for make, cause in faults(refs):
        try:
            audit.exercise(make)
        except AssertionError as exc:
            if cause not in str(exc):
                raise AssertionError(f"expected failure containing {cause!r}, got {exc!r}") from exc
            failures += 1
        else:
            raise AssertionError(f"missed fault {cause!r}")
    print("PASS", counts, f"per control, 2 controls, {failures} faults caught")


if __name__ == "__main__":
    main()
