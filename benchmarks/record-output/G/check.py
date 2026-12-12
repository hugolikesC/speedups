"""Self-test the audit with a separate JSON writer and deliberate faults."""

from copy import deepcopy
import json
import sys

import audit


_ESCAPES = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f",
            "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def _quote(text):
    assert type(text) is str
    out = ['"']
    for c in text:
        n = ord(c)
        if c in _ESCAPES:
            out.append(_ESCAPES[c])
        elif 32 <= n < 127:
            out.append(c)
        elif n <= 0xffff:
            out.append(f"\\u{n:04x}")
        else:
            high, low = divmod(n - 0x10000, 1024)
            out.append(f"\\u{high+0xd800:04x}\\u{low+0xdc00:04x}")
    return "".join(out) + '"'


def _write(value, depth=0):
    if value is None:
        return "null"
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) is int:
        assert abs(value) <= 10**18
        return str(value)
    if type(value) is str:
        return _quote(value)
    assert depth < 32
    if type(value) is list:
        return "[" + ",".join(_write(v, depth + 1) for v in value) + "]"
    assert type(value) is dict
    pairs = (_quote(k) + ":" + _write(v, depth + 1) for k, v in value.items())
    return "{" + ",".join(pairs) + "}"


class _Model:
    """Retain version history solely to check the legality of the test data."""

    def __init__(self):
        self.seen = {}

    def encode(self, table, values):
        assert type(table) is type(values) is dict
        current = {}
        for version, value in values.items():
            assert type(version) is int and version >= 0
            text = _write(value)
            assert self.seen.setdefault(version, text) == text
            current[version] = text
        rows = []
        for name, version in sorted(table.items()):
            assert type(version) is int and version in current
            rows.append("[" + _quote(name) + "," + current[version] + "]")
        if not rows:
            return b"[]\n"  # Sharing an immutable result is legal.
        return ("[" + ",".join(rows) + "]\n").encode("ascii")


def _fault(kind):
    shared = {}

    class Broken:
        def __init__(self):
            self.old = None
            self.calls = 0

        def encode(self, table, values):
            correct = audit._oracle(table, values)
            self.calls += 1
            if kind == "newline":
                return correct[:-1]
            if kind == "buffer":
                return bytearray(correct)
            if kind == "raise":
                raise ValueError("test failure")
            if kind == "nested" and 99 in values:
                values[99]["unused"][0] = 1  # True == 1, but the caller sees a change.
            if kind == "reorder" and len(table) > 1:
                key = next(iter(table))
                table[key] = table.pop(key)
            if kind == "replace" and 99 in values:
                values[99] = deepcopy(values[99])
            if kind == "deferred":
                if table == {"": 0}:
                    self.old = table
                if self.calls == 11 and self.old is not None:
                    self.old.clear()
            if kind == "equality":
                rows = [(k, values[v]) for k, v in sorted(table.items())]
                if self.old == rows:
                    return self.output
                self.old, self.output = rows, correct
            if kind == "payload_order":
                rows = [[k, values[v]] for k, v in sorted(table.items())]
                return (json.dumps(rows, sort_keys=True, separators=(",", ":")) + "\n").encode()
            if kind == "aliases":
                only_one = {v: k for k, v in table.items()}
                return audit._oracle({k: v for v, k in only_one.items()}, values)
            if kind == "escaped":
                names = sorted(table, key=_quote)
                rows = ("[" + _quote(k) + "," + _write(values[table[k]]) + "]"
                        for k in names)
                return ("[" + ",".join(rows) + "]\n").encode("ascii")
            if kind == "identity":
                if self.old is table:
                    return self.output
                self.old, self.output = table, correct
            if kind == "shared":
                return shared.setdefault(tuple(sorted(table.items())), correct)
            if kind == "hash":
                by_hash = {hash(v): obj for v, obj in values.items()}
                return audit._oracle({k: hash(v) for k, v in table.items()}, by_hash)
            if kind == "boundary" and len(table) > 256:
                return correct[:-2] + b"\n"
            if kind == "truncated" and len(correct) == 65536:
                return correct[:-1]
            if kind == "late" and self.calls == 4000:
                return correct + b"\n"
            return correct

    return Broken


def check():
    names = {"\U00010000": 2, "\ue000": 1, "\ud800\udc00": 0}
    assert audit._oracle(names, {0: 0, 1: 1, 2: 2}) == (
        b'[["\\ud800\\udc00",0],["\\ue000",1],["\\ud800\\udc00",2]]\n'
    )
    states = []
    audit._transitions(lambda t, v: states.append(tuple(sorted(t.items()))))
    assert len(set(states)) == 64 and len(states) == 4097
    assert len(set(zip(states, states[1:]))) == 64**2
    assert hash(0) == hash(sys.hash_info.modulus) == hash(2 * sys.hash_info.modulus)
    lengths = []
    audit._lengths(lambda t, v: lengths.append(len(audit._oracle(t, v))))
    assert lengths == [n + d for n in (256, 4096, 65536) for d in (-1, 0, 1) for _ in range(2)]
    total = audit.exercise(_Model)
    assert total == 4840
    tests = {
        "newline": "differs at byte", "buffer": "expected bytes", "raise": "raised ValueError",
        "nested": "input changed", "reorder": "input changed", "replace": "input changed",
        "deferred": "payloads[2] input changed", "equality": "differs at byte", "escaped": "unicode[",
        "payload_order": "payloads[13]", "aliases": "payloads[3]", "boundary": "ranges[",
        "identity": "recycle[", "shared": "right[", "hash": "transitions[",
        "truncated": "lengths[", "late": "transitions[3999]",
    }
    for kind, message in tests.items():
        try:
            audit.exercise(_fault(kind))
        except AssertionError as error:
            assert message in str(error), (kind, error)
        else:
            raise AssertionError(f"undetected fault {kind}")
    print(f"{total} snapshots passed, all 4096 transitions covered, {len(tests)} faults rejected")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable self-test assertions.")
    check()
