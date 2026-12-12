"""Self-test the differential audit with independent bytes and injected errors."""

from collections import Counter
import json

import audit


def require(condition, message):
    if not condition:
        raise AssertionError(message)


# Separate ASCII writer for this small domain. Never decode a JSON snapshot.
_SHORT = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f",
          "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def quote(text):
    require(type(text) is str, "non-string key")
    chunks = ['"']
    for char in text:
        code = ord(char)
        if char in _SHORT:
            chunks.append(_SHORT[char])
        elif 32 <= code < 127:
            chunks.append(char)
        elif code <= 0xffff:
            chunks.append(f"\\u{code:04x}")
        else:
            high, low = divmod(code - 0x10000, 1024)
            chunks.append(f"\\u{0xd800+high:04x}\\u{0xdc00+low:04x}")
    chunks.append('"')
    return "".join(chunks)


def token(value, depth=0):
    if value is None:
        return "null"
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) is int:
        require(abs(value) <= 10**18, "integer out of bounds")
        return str(value)
    if type(value) is str:
        return quote(value)
    require(depth < 32, "payload too deep or cyclic")
    if type(value) is list:
        return "[" + ",".join(token(v, depth+1) for v in value) + "]"
    require(type(value) is dict, "non-JSON payload")
    fields = (quote(k) + ":" + token(v, depth+1) for k, v in value.items())
    return "{" + ",".join(fields) + "}"


class Independent:
    """Freeze each row as text immediately. Sort by code points before joining."""

    def __init__(self):
        self.rows = {}

    def apply(self, changes, removed):
        require(type(changes) is dict and type(removed) is tuple, "edit containers")
        for name in removed:
            require(type(name) is str, "non-string removal")
            if name in self.rows:
                del self.rows[name]
        for name, value in changes.items():
            self.rows[name] = "[" + quote(name) + "," + token(value) + "]"
        order = sorted(self.rows, key=lambda k: tuple(map(ord, k)))
        return ("[" + ",".join(self.rows[k] for k in order) + "]\n").encode("ascii")


_COUNTS = {
    "basic": 14, "splice": 9, "collisions": 15, "ordering": 10, "values": 29,
    "aliases": 11, "phases": 56, "tour": 901, "recycle": 1027, "left": 4, "right": 4,
}
_ANCHORS = {
    ("basic", 0): b'[]\n',
    ("basic", 2): b'[["",false],["a",true],["b",null]]\n',
    ("basic", 7): b'[["a",1],["b",{"a":true,"z":0}]]\n',
    ("splice", 1): b'[["a",[["m",1],["z",2],["m",1]]],["m",-1000000000000000000],["z",2]]\n',
    ("collisions", 0): b'[["\\ud800\\udc00",7]]\n',
    ("collisions", 1): b'[["\\ud800\\udc00",7]]\n',
    ("collisions", 2): b'[["\\ue000",8],["\\ud800\\udc00",7]]\n',
    ("collisions", 4): b'[["\\ud800\\udc00",9],["\\ue000",8],["\\ud800\\udc00",7]]\n',
    ("collisions", 9): b'[["",{"\\ud800\\udc00":0,"\\ud800\\udc00":false,"\\ue000":1}]]\n',
    ("collisions", 11): b'[["\\ud800\\udc00",5],["\\ud800\\udc00",5]]\n',
    ("collisions", 12): b'[["\\ud800\\udc00",5],["\\ud800\\udc00",6]]\n',
    ("aliases", 3): b'[["",{"a":0,"z":[1]}],["b",[[true],[true]]],["x",null]]\n',
    ("aliases", 7): b'[["",{"a":0,"z":[1]}],["b",{"a":0,"z":[false,{"n":8}]}],["x",null]]\n',
    ("left", 3): b'[["a",2],["b",[1]]]\n',
    ("right", 3): b'[["a",3]]\n',
}


def check_events():
    counts, encoders = Counter(), {}
    observed, populations, widths = set(), [], []
    for name, changes, removed, recycled in audit._events():
        i = counts[name]
        counts[name] += 1
        if name not in encoders:
            encoders[name] = Independent()
        encoder = encoders[name]
        result = encoder.apply(changes, removed)
        if (name, i) in _ANCHORS:
            require(result == _ANCHORS[name, i], f"bad literal {name} {i}")
            observed.add((name, i))
        if name == "phases":
            populations.append(len(encoder.rows))
            widths.append(len(changes))
        if name == "aliases" and i == 0:
            require(changes[""]["z"] is changes["b"][0] is changes["b"][1], "alias lost")
        if name == "recycle" and i <= 1025:
            if i == 0:
                original = changes
                packet = next(iter(changes.values()))
                child = packet["value"]
            require(recycled and changes is original, "outer dict not reused")
            for obj in changes.values():
                require(obj is packet and obj["value"] is obj["copy"] is child, "inner alias")
                require(child[0] == i, "stale child")
    require(counts == _COUNTS and observed == set(_ANCHORS), "fixture inventory")
    require(populations == [257]*46 + [0, 0, 1, 257, 256, 255, 256, 257, 257, 257],
            "wrong table sizes")
    sweep = widths[4:43]
    require(sweep == sweep[::-1] and sum(sweep) == 2773 and max(sweep) == 257, "edit sweep")
    return sum(counts.values())


def check_tour():
    # Recover the labelled edges from the public edit objects alone.
    names = ("", "z")
    codes = {'{"x":[0],"y":1}': 1, '{"y":true,"x":[false]}': 2}
    frames = audit._tour()
    require(next(frames) == ({}, ()), "initial empty call")
    state = (0, 0)
    seen, orders = set(), set()
    changed = [0, 0, 0]
    count = duplicates = overlapping = readded = 0
    for changes, removed in frames:
        count += 1
        require((set(changes) | set(removed)) <= set(names), "unknown tour name")
        if len(changes) == 2:
            orders.add(tuple(changes))
        labels = tuple((removed.count(k), codes[token(changes[k])] if k in changes else 0)
                       for k in names)
        require(all(n <= (2 if w else 3) for n, w in labels), "invalid tour label")
        seen.add((state, labels))
        common = set(removed).intersection(changes)
        duplicates += len(set(removed)) != len(removed)
        overlapping += bool(common)
        readded += any(names[i] in common and state[i] for i in range(2))
        after = list(state)
        for k in removed:
            after[names.index(k)] = 0
        for k, v in changes.items():
            after[names.index(k)] = codes[token(v)]
        changed[sum(x != y for x, y in zip(state, after))] += 1
        state = tuple(after)
    require(len(seen) == count == 900 and state == (0, 0), "open or incomplete tour")
    require(changed == [144, 432, 324] and len(orders) == 2, "tour distribution")
    require((duplicates, overlapping, readded) == (576, 576, 416), "deletion coverage")


def broken(hook):
    class Broken:
        def __init__(self):
            self.encoder = audit.reference()

        def apply(self, changes, removed):
            return hook(self.encoder, changes, removed)

    return Broken


def wrong_order(mode):
    def apply(e, changes, removed):
        e.apply(changes, removed)
        keys = list(e.state)
        if mode == "escaped":
            keys.sort(key=json.dumps)
        elif mode == "nested":
            keys.sort()
        text = json.dumps([[k, e.state[k]] for k in keys], separators=(",", ":"),
                          sort_keys=(mode == "nested"))
        return (text + "\n").encode("ascii")
    return apply


def rollback(e, changes, removed):
    prior = e.state.copy()
    out = e.apply(changes, removed)
    if getattr(e, "last", None) == out:
        e.state = prior
    e.last = out
    return out


def first_match(e, changes, removed):
    if not removed and len(changes) == 1:
        key, value = next(iter(changes.items()))
        if key in e.state:
            before = e.apply({}, ())
            old = token([key, e.state[key]]).encode("ascii")
            new = token([key, value]).encode("ascii")
            e.apply(changes, ())
            return before.replace(old, new, 1)
    return e.apply(changes, removed)


def compare_identity(e, changes, removed):
    if not hasattr(e, "prior"):
        e.prior = {}
    for k in removed:
        e.prior.pop(k, None)
    keep = {k: v for k, v in changes.items() if k not in e.prior or e.prior[k] is not v}
    e.prior.update(changes)
    return e.apply(keep, removed)


def borrow(e, changes, removed):
    out = e.apply(changes, removed)
    e.state.update(changes)
    return out


def reorder(e, changes, removed):
    out = e.apply(changes, removed)
    for item in changes.values():
        if type(item) is dict and item:
            key = next(iter(item))
            item[key] = item.pop(key)
    return out


def break_alias(e, changes, removed):
    out = e.apply(changes, removed)
    for item in changes.values():
        if type(item) is list and len(item) == 2 and type(item[0]) is list and item[0] is item[1]:
            item[1] = item[1].copy()
    return out


def replace_equal(e, changes, removed):
    out = e.apply(changes, removed)
    for k, v in changes.items():
        if type(v) is dict:
            changes[k] = v.copy()
    return out


def late_clear(e, changes, removed):
    out = e.apply(changes, removed)
    if not hasattr(e, "old") and changes:
        e.old = changes
    elif getattr(e, "old", None) is not None:
        if e.old is not changes:
            e.old.clear()
        e.old = None
    return out


def detached_write(e, changes, removed):
    out = e.apply(changes, removed)
    if not changes and hasattr(e, "child"):
        e.child.clear()
    for value in changes.values():
        if type(value) is dict:
            for v in value.values():
                if type(v) is list and v and type(v[-1]) is dict:
                    e.child = v[-1]
    return out


def wrap(e, changes, removed):
    out = e.apply(changes, removed)
    e.tick = (getattr(e, "tick", -1) + 1) % 1024
    if not hasattr(e, "first"):
        e.first = out
    return out if e.tick else e.first


def faults():
    class AlmostBytes(bytes):
        pass

    shared = audit.reference()

    def reset_shared():
        shared.state.clear()
        return shared

    def bad_factory():
        raise ValueError("startup")

    def strict(e, changes, removed):
        for k in removed:
            del e.state[k]
        return e.apply(changes, ())

    def remove_last(e, changes, removed):
        e.apply(changes, ())
        return e.apply({}, removed)

    def identity_deletion(e, changes, removed):
        found = tuple(k for k in removed if any(k is old for old in e.state))
        return e.apply(changes, found)

    def triple(e, changes, removed):
        return e.apply(changes, tuple(k for k in removed if removed.count(k) < 3))

    def equality(e, changes, removed):
        e.apply({}, removed)
        return e.apply({k: v for k, v in changes.items() if e.state.get(k, e) != v}, ())

    def overflow(e, changes, removed):
        out = e.apply(changes, removed)
        return b"[]\n" if len(e.state) == 256 else out

    yield bad_factory, "basic factory raised ValueError"
    yield reset_shared, "left frame 1 byte"
    yield broken(lambda e, c, r: AlmostBytes(e.apply(c, r))), "basic frame 0 expected plain bytes"
    yield broken(lambda e, c, r: bytearray(e.apply(c, r))), "basic frame 0 expected plain bytes"
    yield broken(lambda e, c, r: e.apply(c, r)[:-1]), "basic frame 0 byte 2"
    yield broken(strict), "basic frame 1 apply raised KeyError"
    yield broken(lambda e, c, r: e.apply({k: v for k, v in c.items() if v is not None}, r)), (
        "basic frame 2 byte"
    )
    yield broken(equality), "basic frame 4 byte"
    yield broken(remove_last), "basic frame 5 byte"
    yield broken(lambda e, c, r: e.apply(c, r if c else ())), "basic frame 9 byte"
    yield broken(wrong_order("insertion")), "basic frame 2 byte"
    yield broken(wrong_order("nested")), "basic frame 5 byte"
    yield broken(first_match), "splice frame 1 byte"
    yield broken(wrong_order("escaped")), "collisions frame 2 byte"
    yield broken(rollback), "collisions frame 2 byte"
    yield broken(lambda e, c, r: e.apply(json.loads(json.dumps(c)), r)), "collisions frame 4 byte"
    yield broken(identity_deletion), "ordering frame 8 byte"
    yield broken(borrow), "aliases frame 1 byte"
    yield broken(compare_identity), "aliases frame 6 byte"
    yield broken(reorder), "basic frame 5 caller's dict changed"
    yield broken(replace_equal), "basic frame 5 caller's dict value replaced"
    yield broken(break_alias), "aliases frame 0 caller's list changed"
    yield broken(late_clear), "retained basic frame 2 caller's dict changed"
    yield broken(detached_write), "aliases frame 7 caller's dict changed"
    yield broken(overflow), "phases frame 50 byte"
    yield broken(triple), "tour frame 11 byte"
    yield broken(wrap), "recycle frame 1024 byte"


def main():
    check_tour()
    count = check_events()
    for factory in (Independent, audit.reference):
        require(audit.exercise(factory) == count, "unexpected call count")
    rejected = 0
    for make, expected in faults():
        try:
            audit.exercise(make)
        except AssertionError as exc:
            require(str(exc).startswith(expected), f"wanted {expected!r}, got {exc!r}")
            rejected += 1
        else:
            raise AssertionError(f"missed defect, wanted {expected}")
    require(rejected == 27, "fault inventory changed")
    print(f"OK | {count} frames per factory | 900 distinct tour edges | "
          f"2 correct replays | {rejected} faults detected")


if __name__ == "__main__":
    main()
