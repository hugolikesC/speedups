"""Black-box correctness checks for an insertion-ordered UTF-8 object writer."""

import gc
import json
import sys
from itertools import product
from random import Random


LOW, HIGH = -(1 << 63), (1 << 63) - 1
KEYS = (
    "", "z", "Z", "0", "01", "a", "a\x00", "a\n", "a\\n", '"', "\\", "/",
    "\b\f\r\t", "\x1f", "\x7f", "\x80", "\u07ff", "\u0800", "\ud7ff", "\ue000",
    "\ufeff", "\uffff", "\U00010000", "\U0010ffff", "\u2028", "\u2029",
    "é", "e\u0301", "a long common prefix", "a long common prefix!", "字段",
)
VALUES = (
    LOW, LOW+1, -(10**18)-1, -2, -1, 0, 1, 2, 2**53-1, 2**53+1, 10**18+1, HIGH-1,
    HIGH, None, False, True, "", "null", "0", "false", '"\n\\', "\\n", "\x7f",
    "\x80", "\u2028\u2029", "é", "e\u0301", "\x00", "中", "🙂", "\U0010ffff",
)


def reference(record):
    """Expected bytes for a valid plain record."""
    return json.dumps(record, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _require(ok, why):
    if not ok:
        raise AssertionError(why)


def _unchanged(label, record, pins):
    # No lookup, hashing, equality or formatting of hostile keys or values.
    if dict.__len__(record) != len(pins) or any(
        key is not old_key or value is not old_value
        for (key, value), (old_key, old_value) in zip(dict.items(record), pins)
    ):
        raise AssertionError(f"{label} changed the caller's dictionary")


def _mutable_inputs(record):
    # Our malformed cases have at most one level of plain nested containers.
    items = (record,)
    if isinstance(record, dict):
        snapshot = tuple(dict.items(record))
        yield record, snapshot
        items = (v for _, v in snapshot)
    for value in items:
        if type(value) is dict:
            yield value, tuple(dict.items(value))
        elif type(value) is list:
            yield value, tuple(value)
        elif type(value) is bytearray:
            yield value, bytes(value)


def _tour():
    """One cyclic sequence of all ordered pairs among 41 tiny records."""
    a, b = "group/é", "group/e\u0301"
    tokens = (0, False, 1, True)
    states = [()]
    states.extend(((k, x),) for k in (a, b) for x in tokens)
    states.extend(((k, x), (m, y)) for k, m in ((a, b), (b, a))
                  for x, y in product(tokens, repeat=2))
    record = {}

    def load(state):
        record.clear()
        record.update(state)
        return record

    # Block i starts at i, then visits i,j for every j above i. Boundaries
    # between pairs, blocks and the final return supply the reverse edges.
    for i, state in enumerate(states):
        yield load(state)
        for j in range(i+1, len(states)):
            yield load(state)
            yield load(states[j])
    yield load(states[0])


def _rotations():
    for t in range(31):
        keys = [KEYS[(j+t) % 31].encode().decode() for j in range(31)]
        record = {key: VALUES[(j+2*t) % 31] for j, key in enumerate(keys)}
        yield record
        record[keys[t]] = VALUES[(3*t+1) % 31]
        yield record


def _text():
    for code in (*range(128), 128, 133, 159, 255, 256, 2047, 2048, 0xd7ff,
                 0xe000, 0xfdd0, 0xfffe, 0xffff, 0x10000, 0x1f642, 0x10ffff):
        c = chr(code)
        yield {c: c, "key" + c: "before" + c + "after", c + "/": code}
    # Each CPython string representation needs escapes before and after a
    # non-control character. Changes past an embedded NUL remain significant.
    escapes = "".join(map(chr, range(32))) + '"\\/\x7f'
    for mark in ("x", "ÿ", "中", "🙂"):
        row = {mark + escapes: escapes + mark, escapes + mark: mark + escapes,
               mark + "\0a": mark + "\0x", mark + "\0b": mark + "\0y"}
        yield row
        row[mark + "\0a"] = mark + "\0z"
        yield row
    for n in (*range(65), 127, 128, 129, 255, 256, 257):
        p = "x" * n
        yield {p+'"': p+"\\", p+"\n": p+"\x00", p+"\x7f": p+"\r\n",
               p+"é": "中"+p+"\t", p+"🙂": p+"\x1f"}
    # The writer has no generator-specific key, value or record size cap.
    prefix = "a" * 65536
    yield {prefix+"\x00": "🙂"*4097, prefix: "\x7f"}
    yield {prefix: prefix+'"', "": prefix[-4097:]+"\n"}
    escaped = "\x00" * 10923  # Expands to 65,538 bytes before the quotes.
    yield {escaped: "🙂" + "\x1f"*10923, "tail": 1}
    yield {escaped: "", "tail": 1}


def _numbers():
    for radix, exponents in ((10, range(19)), (2, (7, 15, 29, 30, 31, 32, 53, 60, 62, 63))):
        for exponent in exponents:
            for delta in (-1, 0, 1):
                x = radix**exponent + delta
                for value in (x, -x):
                    if LOW <= value <= HIGH:
                        yield {"n": value, "flag": value < 0, "copy": value}


def _widths():
    record = {}
    for width in (1, 7, 8, 9, 31, 32, 33, 127, 128, 129, 255, 256, 257, 401, 1025, 2, 0):
        record.clear()
        record.update((f"field-{i}", VALUES[i % 31]) for i in reversed(range(width)))
        yield record
        if width:
            key = f"field-{width // 2}"
            record[key.encode().decode()] = record.pop(key)
            yield record


def _churn(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    record = {}
    for i in range(80):
        if i % 17 == 0:
            record.clear()
        for _ in range((1, 7, 3, 0, 23)[i % 5]):
            key = KEYS[pick(31)]
            op = pick(4)
            if op == 0:
                record.pop(key, None)
            else:
                if op == 1:
                    record.pop(key, None)
                record[key] = VALUES[pick(31)]
        yield record if i % 3 else dict(record)


def _bad_records(calls):
    """Build all invalid arguments before beginning dispatch checks."""
    def unexpected(*args, **kwargs):
        calls.append("conversion")
        raise AssertionError("called an unsupported object")

    def collision(self):
        calls.append("hash")
        return hash("same")

    def unequal(self, other):
        calls.append("comparison")
        return self is not other

    class Meta(type):
        __eq__ = unequal
        __ne__ = __hash__ = unexpected

    class Trap(metaclass=Meta):
        __slots__ = ()
        __hash__ = collision
        __eq__ = unequal
        __ne__ = __lt__ = __le__ = __gt__ = __ge__ = unexpected
        __repr__ = __str__ = __format__ = __bytes__ = encode = unexpected
        __index__ = __int__ = __float__ = __bool__ = __len__ = unexpected

    class Text(Trap, str):
        pass

    class Number(Trap, int):
        pass

    class Pretender(Trap):
        @property
        def __class__(self):
            return int

    class Mapping(dict):
        def blocked(*args):
            raise RuntimeError("not an ordinary dictionary")

        __len__ = __iter__ = __getitem__ = keys = items = values = blocked

    class Frame(dict):
        pass

    class Label(str):
        pass

    class Count(int):
        pass

    seed = {"same": 1}
    for bad in (None, [], [("same", 1)], ("same", 1), Mapping(), Mapping(seed), Frame(seed)):
        yield "record", TypeError, seed, bad
    for key in (None, True, 0, 1.0, float("nan"), b"same", ("same",),
                Text("same"), Number(1), Pretender(), Label("same")):
        # A fresh dict is essential. Insertion over an equal old key can
        # preserve the original plain string instead of the intended bad key.
        yield "key", TypeError, seed, {key: 1}
    for good, bad in ((1, Number(1)), ("same", Text("same")), (1, Pretender()),
                      (1, 1.0), (0, -0.0), (None, float("nan")), (None, float("inf")),
                      (None, float("-inf")), (1, 1+0j), ("same", b"same"),
                      ("", [1]), (0, {"nested": "y"}), (True, ()), (0, bytearray(b"x")),
                      ("same", Label("same")), (1, Count(1))):
        yield "value", TypeError, {"same": good}, {"same": bad}

    prior = {"a": 1, "b": False, "c": "old", "d": None}
    partial = {"a": LOW, "b": 'grow\n"🙂' * 9, "c": None, "d": HIGH}
    for key in (Text("same"), Number(1), Pretender(), Label("same")):
        yield "late key", TypeError, prior, {**partial, key: 0}
    for value in (Text("same"), Number(1), Pretender(), 1.0):
        yield "late value", TypeError, prior, {**partial, "same": value}
    for i, key in enumerate(prior):
        for value in (LOW-1, HIGH+1, 2**64, -(2**128), 2**16384, -(2**16384)):
            bad = partial.copy()
            bad[key] = value
            yield f"range slot {i}", ValueError, prior, bad
        for text in ("\ud800", "\udbff", "\udc00", "\udfff", "\ud800\udc00",
                     "a\x00\udfffé", "🙂\ud800\n", "x"*4096 + "\udc00"):
            bad = partial.copy()
            bad[key] = text
            yield f"surrogate value slot {i}", ValueError, prior, bad
            bad = {(text if k == key else k): v for k, v in partial.items()}
            yield f"surrogate key slot {i}", ValueError, prior, bad


def _can_count():
    if sys.implementation.name != "cpython" or not hasattr(sys, "getrefcount"):
        return False
    from sysconfig import get_config_var
    return get_config_var("Py_GIL_DISABLED") not in (1, "1")


def _refs(items):
    gc.collect()
    return tuple(map(sys.getrefcount, items))


class _Audit:
    def __init__(self, make):
        self.factory = make
        self.held = []
        self.rejected = self.clears = self.ref_checks = 0

    def make(self):
        try:
            return self.factory()
        except Exception as exc:
            raise AssertionError(f"make raised {type(exc).__name__}") from exc

    def valid(self, writer, record, label):
        pins = tuple(record.items())
        expected = reference(record)
        try:
            actual = writer.encode(record)
        except Exception as exc:
            raise AssertionError(f"{label} rejected a valid record with {type(exc).__name__}") from exc
        self.last_reply()
        _unchanged(label, record, pins)
        _require(type(actual) is bytes, f"{label} expected plain bytes")
        if actual != expected:
            pos = next((i for i, (a, b) in enumerate(zip(actual, expected)) if a != b),
                       min(len(actual), len(expected)))
            raise AssertionError(f"{label} byte {pos} expected {expected[pos:pos+36]!r}, "
                                 f"got {actual[pos:pos+36]!r}")
        self.held.append((label, actual, expected))

    def invalid(self, writer, record, kind, label):
        frozen = list(_mutable_inputs(record))
        try:
            writer.encode(record)
        except kind:
            self.rejected += 1
        except Exception as exc:
            raise AssertionError(f"{label} expected {kind.__name__}, got {type(exc).__name__}") from exc
        else:
            raise AssertionError(f"{label} missing {kind.__name__}")
        self.last_reply()
        for obj, before in frozen:
            if type(obj) is list:
                _require(len(obj) == len(before) and all(a is b for a, b in zip(obj, before)),
                         f"{label} changed a list")
            elif type(obj) is bytearray:
                _require(bytes(obj) == before, f"{label} changed a bytearray")
            else:
                _unchanged(label, obj, before)

    def clear(self, writer):
        try:
            result = writer.clear()
        except Exception as exc:
            raise AssertionError(f"clear raised {type(exc).__name__}") from exc
        _require(result is None, "clear must return None")
        self.last_reply()
        self.clears += 1

    def interleave(self):
        a, b = self.make(), self.make()
        _require(a is not b, "factory reused a writer")
        self.valid(a, {}, "empty")
        shared = {"z": 1, "": False, "a": None}
        self.valid(a, shared, "insertion order")
        self.valid(b, shared, "shared record")
        shared["z"], shared[""] = True, 0
        self.valid(a, shared, "equal booleans and integers")
        shared["z"] = shared.pop("z")
        self.valid(a, shared, "pure reorder")
        self.invalid(a, {"z": LOW, "": "\ud800"}, ValueError, "sibling rejection")
        self.valid(b, shared, "sibling after rejection")
        self.valid(a, {"a": 1}, "recovery after rejection")
        self.retained()
        shared.clear()
        self.valid(b, shared, "caller cleared")
        self.clear(a)
        self.clear(a)
        shared.update({"line\n": "first\r\nsecond", "\\n": '"/\\'})
        self.valid(b, shared, "embedded newline")
        self.valid(a, {"\x7f": "x\x7fy"}, "DEL")
        self.valid(b, {"é": "é", "e\u0301": "\u2028\u2029🙂"}, "UTF-8")
        self.valid(a, {"lo": LOW, "hi": HIGH}, "signed limits")
        self.valid(b, {"wide": 10**18+1}, "nineteen digits")

        class Row:
            pass

        x, y = Row(), Row()
        x.name, x.count, x.active = "tea", 1, True
        y.active, y.count, y.name = False, 0, "milk"
        self.valid(a, vars(x), "attributes A")
        self.valid(b, vars(y), "attributes B")
        del x.count
        x.count = 2
        self.valid(b, vars(x), "attribute reinsertion")
        mixed = {1: 0, "name": "tea", "active": True, "count": 2}
        del mixed[1]
        self.valid(a, mixed, "deleted non-string key")

    def rejection_stream(self):
        calls = []
        cases = list(_bad_records(calls))
        calls.clear()  # Constructing a test dict legitimately hashes its own key.
        writer = self.make()
        for i, (name, kind, before, bad) in enumerate(cases):
            label = f"{name} case {i}"
            if i % 4 == 0:
                self.invalid(writer, bad, kind, label + " cold")
            self.valid(writer, before, label + " seed")
            self.invalid(writer, bad, kind, label)
            self.invalid(writer, bad, kind, label + " repeat")
            if calls:
                raise AssertionError(f"{label} dispatched {calls[0]}")
            # Restore the earlier fields and change a single one. A writer
            # may discard its entire cache or keep any still-valid work.
            repaired = before.copy()
            repaired[next(reversed(repaired))] = i + 17
            if type(bad) is dict:
                bad.clear()
                bad.update(repaired)
                repaired = bad
            self.valid(writer, repaired, label + " repaired")
            self.valid(writer, before, label + " restored")
            if i % 4 == 3:
                self.clear(writer)

        class Almost(int):
            def __eq__(self, other):
                calls.append("comparison")
                return True

        wide = {f"item-{i}": i for i in range(32)}
        wide["same"] = 1
        self.valid(writer, wide, "wide seed")
        wide["same"] = Almost(1)
        self.invalid(writer, wide, TypeError, "wide subclass")
        self.invalid(writer, wide, TypeError, "wide subclass repeat")
        wide["same"] = True
        self.valid(writer, wide, "wide repaired")
        self.clear(writer)
        _require(not calls, "dispatch on a retained rejected object")

    def rollback(self):
        # Reuse the same dict and immediately retry after ONE failed mixed edit.
        # The next call can restore the original prefix or keep the attempted one.
        writer = self.make()
        old = {"a": False, "b": "old", "c": HIGH, "d": None, "tail": 0}
        prefix = {"a": 0, 'q"': "grow\\\n🙂"*17, "b": LOW}
        new = {**prefix, "d": True, "tail": 0}
        record = {}
        for tag, k, v, kind in (
            ("key", 3, 0, TypeError), ("value", "d", [0], TypeError),
            ("text", "d", "é\udfff", ValueError), ("label", "\ud800", 1, ValueError),
            ("integer", "d", HIGH+1, ValueError),
        ):
            for retry in (old, new):
                record.clear()
                record.update(old)
                self.valid(writer, record, f"mixed {tag} seed")
                record.clear()
                record.update(prefix)
                record[k] = v
                record["tail"] = 1
                self.invalid(writer, record, kind, f"mixed {tag}")
                record.clear()
                record.update(retry)
                record["tail"] = 2
                self.valid(writer, record, f"mixed {tag} retry")
                record["tail"] = 0
                self.valid(writer, record, f"mixed {tag} tail")
        self.clear(writer)

    def storage(self):
        if not _can_count():
            return
        writer = self.make()
        records = tuple({
            f"key-{i}-{j}-" + "k"*50: (10**15 + 100*i + j if j % 2 else f"{i}/{j}" + "λ"*50)
            for j in range(n)
        } for i, n in enumerate((9, 9, 31, 1, 5, 5, 10, 9, 4, 4)))
        errors = {5: ValueError, 7: TypeError, 9: ValueError}
        for i, value in zip(errors, ("tail"*20 + "\udfff", bytearray(b"bad"), HIGH+1)):
            records[i][f"late-invalid-{i}"] = value
        del value
        leaves = tuple(x for d in records for pair in d.items() for x in pair)
        dictionaries, payloads = _refs(records), _refs(leaves)
        start = len(self.held)
        for i in range(len(records)):
            if i in errors:
                self.invalid(writer, records[i], errors[i], f"storage rejection {i}")
            else:
                self.valid(writer, records[i], f"storage {i}")
            _require(_refs(records) == dictionaries, "retained a caller dict")
            self.ref_checks += 1
            if i == 3 or i in errors:
                self.clear(writer)
                _require(_refs(leaves) == payloads, "clear retained keys or values")
                # These replies are unique. Pairs give the caller the same
                # reference pattern for each actual result and its oracle copy.
                kept = self.held[start:]
                results = tuple(x for _, x, _ in kept)
                copies = tuple(y for _, _, y in kept)
                _require(_refs(results) == _refs(copies), "clear retained a reply")
                self.ref_checks += 2
        self.valid(writer, {}, "reuse after release")

    def last_reply(self):
        if self.held:
            label, actual, expected = self.held[-1]
            _require(actual == expected, f"{label} old reply changed")

    def retained(self):
        for label, actual, expected in self.held:
            _require(actual == expected, f"{label} old reply changed")

    def finish(self):
        self.retained()
        return {"replies": len(self.held), "rejected": self.rejected,
                "clears": self.clears, "reference_checks": self.ref_checks}


def exercise(make):
    """Audit a callable factory. Return integer counts or raise AssertionError."""
    suite = _Audit(make)
    suite.interleave()
    suite.rejection_stream()
    suite.rollback()
    suite.storage()
    writer = suite.make()
    for name, stream in (
        ("text", _text()), ("integers", _numbers()), ("width", _widths()),
        ("rotation", _rotations()), ("pairs", _tour()),
        ("churn-1", _churn(1)), ("churn-2", _churn(2)),
    ):
        for index, record in enumerate(stream):
            suite.valid(writer, record, f"{name} frame {index}")
        suite.clear(writer)
    return suite.finish()
