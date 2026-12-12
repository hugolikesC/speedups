"""Run with python3 -B check.py beside objects.py."""

import json
from itertools import product

from objects import make


def reference(record):
    return json.dumps(
        record, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode("utf-8")


def checked(writer, record):
    before = tuple((id(k), id(v)) for k, v in record.items())
    expected = reference(record)
    reply = writer.encode(record)
    assert type(reply) is bytes and reply == expected
    assert before == tuple((id(k), id(v)) for k, v in record.items())
    return reply


def transitions():
    a, b = make(), make()
    assert a is not b and a.clear() is None
    controls = "".join(map(chr, range(32))) + '"\\/\x7f'
    text = "é e\u0301 中 🙂 \u2028\u2029 \ud7ff\ue000 \uffff\U0010ffff"
    record = {"": controls, controls: text, text: "", "lo": -(1 << 63),
              "hi": (1 << 63) - 1, "flag": True, "n": None}
    first = checked(a, record)
    rebuilt = {k.encode().decode(): v.encode().decode() if type(v) is str else v
               for k, v in record.items()}
    assert checked(a, rebuilt) is first
    assert checked(b, {}) == b"{}"

    record[""] = record.pop("")  # Same dictionary equality, new insertion order.
    assert checked(a, record) != first
    old = checked(b, record)
    record["renamed"] = record.pop(text)
    checked(a, record)
    assert a.clear() is None and a._last is None
    assert checked(b, dict(reversed(tuple(record.items())))) != old
    assert first == reference(rebuilt)
    assert checked(a, rebuilt) == first

    record.clear()
    checked(a, record)
    for values in product((0, False, 1, True, None, ""), repeat=3):
        record.update(zip(("a", "b", "c"), values))
        checked(a, record)
        if values[2] is None:
            assert a.clear() is None
        checked(b, record)
    record.clear()
    checked(a, record)
    assert b.clear() is None and b.clear() is None
    assert checked(b, rebuilt) == first


def forbidden(*args, **kwargs):
    raise AssertionError("an unsupported object was called")


class Meta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Trap(metaclass=Meta):
    __lt__ = __le__ = __eq__ = __ne__ = __ge__ = __gt__ = forbidden
    __bool__ = __str__ = __repr__ = __int__ = __index__ = forbidden
    __iter__ = __len__ = __getitem__ = __format__ = items = forbidden
    armed = False

    def __hash__(self):
        if self.armed:
            forbidden()
        return 43


class BadStr(Trap, str):
    pass


class BadInt(Trap, int):
    pass


class BadDict(Trap, dict):
    pass


def rejections():
    writer = make()
    good = {"prefix": "x", "item": 1, "tail": "z"}

    def reject(record, error):
        before = checked(writer, good)
        try:
            writer.encode(record)
        except error:
            pass
        else:
            raise AssertionError(f"missing {error.__name__}")
        assert checked(writer, good) == before
        checked(writer, dict(good, tail="repaired"))

    for bad in (None, [], (), BadDict(good)):
        reject(bad, TypeError)
    for bad in (0, True, None, b"item", BadStr("item"), Trap()):
        record = {"prefix": "x", bad: 1, "tail": "z"}
        if type(bad) is BadStr or type(bad) is Trap:
            bad.armed = True
        reject(record, TypeError)
    loop = dict(good)
    loop["tail"] = loop
    reject(loop, TypeError)
    reject(dict(good, tail=BadStr("z")), TypeError)
    for bad in (1.0, float("nan"), float("inf"), b"text", {}, [], BadInt(1),
                BadStr("z"), Trap()):
        if type(bad) is Trap or type(bad) is BadInt or type(bad) is BadStr:
            bad.armed = True
        reject(dict(good, item=bad), TypeError)
        reject(dict(good, prefix=42, tail=bad), TypeError)
    for bad in (-(1 << 63) - 1, 1 << 63, 1 << 20000):
        reject(dict(good, item=bad), ValueError)
    for bad in ("\ud800", "a\udfff", "\ud83d\ude42"):
        reject({"prefix": "x", bad: 1, "tail": "z"}, ValueError)
        reject(dict(good, tail=bad), ValueError)
        record = dict(good)
        checked(writer, record)
        record["item"] = bad
        reject(record, ValueError)
        record["item"] = "🙂"
        checked(writer, record)


if __name__ == "__main__":
    transitions()
    rejections()
    print("ok - ordered UTF-8, transitions, validation and recovery")
