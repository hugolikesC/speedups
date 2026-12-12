"""Black-box checks for complete JSON snapshots after record edits."""

from copy import deepcopy
from itertools import product
import json


class _Replay:
    def __init__(self):
        self.state = {}

    def apply(self, changes, removed):
        for name in removed:
            self.state.pop(name, None)
        # A fresh deepcopy memo on every call separates successive revisions.
        self.state.update(deepcopy(changes))
        rows = [[key, self.state[key]] for key in sorted(self.state)]
        text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        return (text + "\n").encode("ascii")


def reference():
    """Return an empty encoder that renders the whole state after every edit."""
    return _Replay()


def _pin(root, earlier=()):
    """Remember order, identity and shared children without flattening JSON."""
    saved, seen, pending = [], set(), [root]
    # The caller has finished editing the recycled buffers for this step.
    # Also protect earlier children no longer reachable from the current dict.
    pending.extend(obj for obj, _ in earlier)
    while pending:
        obj = pending.pop()
        if type(obj) not in (dict, list) or id(obj) in seen:
            continue
        seen.add(id(obj))
        saved.append((obj, obj.copy()))
        pending.extend(obj.values() if type(obj) is dict else obj)
    return saved


def _check_inputs(where, saved):
    for obj, prior in saved:
        if len(obj) != len(prior) or any(a is not b for a, b in zip(obj, prior)):
            raise AssertionError(f"{where} caller's {type(obj).__name__} changed")
        if type(obj) is dict and any(obj[k] is not v for k, v in prior.items()):
            raise AssertionError(f"{where} caller's dict value replaced")


def _compare(where, expected, actual):
    if type(actual) is not bytes:
        raise AssertionError(f"{where} expected plain bytes, got {type(actual).__name__}")
    if expected != actual:
        offset = next((i for i, (x, y) in enumerate(zip(expected, actual)) if x != y),
                      min(len(expected), len(actual)))
        raise AssertionError(
            f"{where} byte {offset} expected {expected[offset:offset+36]!r} "
            f"({len(expected)} bytes), got {actual[offset:offset+36]!r} "
            f"({len(actual)} bytes)"
        )


def _basic():
    yield {}, ()
    yield {}, ("", "missing", "", "missing")
    yield {"b": None, "": False, "a": True}, ()
    yield {}, ()
    yield {"a": 1, "": 0}, ()
    yield {"b": {"z": False, "a": 1}}, ("b", "b", "", "missing")
    yield {"b": {"z": 0, "a": True}}, ()
    yield {"b": {"a": True, "z": 0}}, ()
    yield {"b": {"a": True, "z": 0}}, ("a", "a")
    yield {}, ("b", "b", "")
    yield {"": None}, ("", "missing", "")
    yield {}, ("",)
    yield {"a": "back", "b": []}, ()
    yield {}, ()


def _splice():
    # Two entire top-level rows also occur as JSON inside an earlier record.
    row = ["m", 1]
    yield {"z": 2, "m": 1, "a": [row, ["z", 2], row]}, ()
    yield {"m": -(10**18)}, ()
    yield {"m": 1}, ()
    yield {}, ("m", "m")
    yield {"m": 1, "b": "],[\"z\",2]"}, ()
    yield {"z": 3}, ("a",)
    yield {"0": False, "a": [["m", 1], ["z", 3]]}, ()
    yield {"m": 3, "z": 1}, ()
    yield {}, ("0", "b", "z")


_PAIR = "\ud800\udc00"
_SINGLE = "\U00010000"
_MIDDLE = "\ue000"


def _collisions():
    # The first two replies match exactly, but the second name sorts later.
    yield {_PAIR: 7}, ()
    yield {_SINGLE: 7}, (_PAIR, _PAIR)
    yield {_MIDDLE: 8}, ()
    yield {}, (_PAIR,)
    yield {_PAIR: 9}, ()
    yield {}, (_SINGLE, _SINGLE)
    yield {_SINGLE: 1, _MIDDLE: 2, _PAIR: 3}, (_PAIR, _SINGLE, _MIDDLE, _PAIR)
    yield {"": {_SINGLE: True, _PAIR: 1, _MIDDLE: False}}, ()
    yield {"": {_PAIR: 0, _SINGLE: False, _MIDDLE: 1}}, (_MIDDLE,)
    yield {}, (_PAIR, _SINGLE)
    yield {}, ()
    # Distinct table positions can have identical complete row bytes.
    yield {_PAIR: 5, _SINGLE: 5}, ("",)
    yield {_SINGLE: 6}, ()
    yield {_MIDDLE: 7}, ()
    yield {}, (_PAIR,)


def _ordering():
    def fresh():
        return b"inventory/\x00region-\xc3\xa9/19".decode("utf-8")

    names = (
        "", "\x00", "\x00x", "\t", "\n", "\\n", "\r", "\x1f", " ", '"', "/",
        "10", "2", "A", "[", "\\", "a", "a\x00", "a\n", "a ", "a0", "aa",
        "e\u0301", "z", "\x7f", "\x80", "é", "\u2028", "\u2029", "\ud7ff",
        "\ud800", _PAIR, _PAIR + "a", "\udbff\udfff", "\udc00", "\udfff",
        _MIDDLE, "\uffff", _SINGLE, _SINGLE + "a", "\U0001f600", "\U0010ffff",
        "prefix" * 32, "prefix" * 32 + "\x00", "prefix" * 32 + "!",
    )
    yield {k: i for i, k in reversed(list(enumerate(names)))}, ("", "", "gone")
    yield {}, names[1::2] + names[1::4]
    yield {k: [k, i] for i, k in enumerate(reversed(names[1::2]))}, names[::4]
    yield {k: {k: None, k + ".": False} for k in names}, names[::-3]
    yield {}, names[::-1] + names
    yield {"a": "\b\f\n\r\t\"\\/\x7f", "": "\x00", "\n": "],[\"x\",null]"}, ()
    # Reconstruct equal names as a reader of independent events might do.
    yield {fresh(): 7}, ()
    yield {fresh(): 8}, ()
    yield {}, (fresh(), fresh())
    yield {fresh(): 9}, (fresh(),)


def _values():
    for value in (
        None, False, 0, True, 1, -1, -2, 2**53, 2**53+1, 10**18, -(10**18),
        "1", "null", "", [], {}, [[], {}, None, True, 1, False, 0],
        "".join(map(chr, range(128))), "🙂", "\ud83d\ude42", "\ud800", "\udfff",
        "\\udfff", "\n", "\\n", {"\n": ["é", "e\u0301"], "": "\x00"},
    ):
        yield {"one": value}, ()
    deep = []
    for level in range(31):
        deep = [deep] if level % 2 else {"": deep}
    yield {"one": deep}, ()
    yield {"two": -1}, ()
    yield {"one": []}, ("two", "one", "two")


def _aliases():
    leaf = [True]
    obj = {"z": leaf, "a": 0}
    changes = {"": obj, "b": [leaf, leaf]}
    yield changes, ()
    # Old payloads are snapshots, even through a shared mutable child.
    leaf[0] = 1
    obj["z"] = obj.pop("z")
    changes.clear()
    yield changes, ()
    changes["x"] = None
    yield changes, ()
    changes.clear()
    changes[""] = obj
    yield changes, ("missing", "", "")
    changes["b"] = obj
    yield changes, ()
    leaf[:] = [False, {"n": 7}]
    del changes[""]
    yield changes, ("b", "b")
    leaf[1]["n"] = 8
    yield changes, ()
    leaf[1]["n"] = 99
    changes.clear()
    yield changes, ()
    # An earlier record can itself become the next top-level edit mapping.
    yield obj, ("x",)
    obj.clear()
    leaf.clear()
    yield {"force": "refresh"}, ()
    yield {}, ()


def _recycle():
    # All three containers keep their identities for more than 1,024 calls.
    changes, child, packet = {}, [], {}
    names = ("ax", "by", "cz", "dw", "ev", "fu", "gt")
    for tick in range(1025):
        k = names[tick % len(names)]
        child[:] = [tick, tick % 2 == 0]
        packet.clear()
        packet["value"] = child
        packet["copy"] = child
        changes.clear()
        if tick % 5:
            changes[k] = packet
        if tick % 11 == 0:
            changes[names[(tick + 2) % len(names)]] = packet
        yield changes, (k, k) if tick % 3 == 0 else ()
    changes.clear()
    packet.clear()
    child.clear()
    yield changes, ()
    yield {"!": "end"}, ()


def _phases():
    names = tuple(f"row-{i:03d}" for i in range(257))
    yield {k: i for i, k in enumerate(reversed(names))}, ()
    yield {}, ()
    yield {names[128]: "x" * 1024 + "\n\U0001f600"}, ()
    yield {names[-1]: None, names[0]: [], names[128]: 0}, ()
    counts = (1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65,
              127, 128, 129, 255, 256, 257)
    for epoch, count in enumerate(counts + counts[-2::-1]):
        positions = [(67*i + 19*epoch) % len(names) for i in range(count)]
        yield {names[i]: {"epoch": epoch, "id": i, "ok": i % 2 == 0}
               for i in positions}, ()
    # Replace half the key set without changing cardinality.
    other = tuple(f"alt-{i:03d}" for i in range(129))
    yield {k: [i] for i, k in enumerate(other)}, names[::2] + names[::-2]
    yield {}, ()
    yield {k: k for k in names}, other + names[1::2]
    yield {}, names + names[::-1]
    yield {}, ()
    yield {names[128]: "new"}, (names[128], names[128])
    yield {k: 0 for k in reversed(names)}, ()
    yield {}, (names[128],)
    yield {}, (names[-1],)
    yield {names[128]: 0}, ()
    yield {names[-1]: 0}, ()
    yield {names[1]: -1}, ()
    yield {}, ()


def _tour():
    """Visit every two-key pre-state and pair of edit labels exactly once."""
    # (deletion count, write code). Code zero means no assignment.
    actions = [(n, 0) for n in range(4)] + [(n, v) for v in (1, 2) for n in range(3)]
    labels = list(product(actions, repeat=2))
    cursor = {}
    stack = [((0, 0), None)]
    path = []
    while stack:
        state, incoming = stack[-1]
        i = cursor.get(state, 0)
        if i == len(labels):
            stack.pop()
            if incoming is not None:
                path.append(incoming)
        else:
            edge = labels[i]
            cursor[state] = i + 1
            dest = tuple(write or (0 if n else old)
                         for old, (n, write) in zip(state, edge))
            stack.append((dest, edge))

    names = ("", "z")
    yield {}, ()
    for i, edge in enumerate(reversed(path)):
        order = (1, 0) if i % 2 else (0, 1)
        removed = tuple(names[j] for copy in range(3) for j in order if copy < edge[j][0])
        changes = {}
        for j in order:
            write = edge[j][1]
            if write == 1:
                changes[names[j]] = {"x": [0], "y": 1}
            elif write == 2:
                changes[names[j]] = {"y": True, "x": [False]}
        yield changes, removed


def _events():
    for name, stream, recycled in (
        ("basic", _basic(), False),
        ("splice", _splice(), False),
        ("collisions", _collisions(), False),
        ("ordering", _ordering(), False),
        ("values", _values(), False),
        ("aliases", _aliases(), True),
        ("phases", _phases(), False),
        ("tour", _tour(), False),
        ("recycle", _recycle(), True),
    ):
        for changes, removed in stream:
            yield name, changes, removed, recycled

    for name, changes, removed in (
        ("left", {"a": 2}, ()),
        ("right", {}, ("a",)),
        ("left", {}, ()),
        ("right", {"a": 3, "b": []}, ()),
        ("left", {"b": [1]}, ()),
        ("right", {}, ("b", "b")),
        ("left", {}, ()),
        ("right", {}, ()),
    ):
        yield name, changes, removed, False


def exercise(make):
    """Check factories independently. Return the call count or raise AssertionError."""
    sessions, history, buffers = {}, [], {}
    for name, changes, removed, recycled in _events():
        if name not in sessions:
            try:
                subject = make()
            except Exception as exc:
                raise AssertionError(f"{name} factory raised {type(exc).__name__}") from exc
            sessions[name] = (reference(), subject, 0)
        oracle, subject, index = sessions[name]
        sessions[name] = (oracle, subject, index + 1)
        where = f"{name} frame {index}"
        saved = _pin(changes, buffers.get(name, ()))
        if recycled:
            buffers[name] = saved
        expected = oracle.apply(changes, removed)
        try:
            actual = subject.apply(changes, removed)
        except Exception as exc:
            raise AssertionError(f"{where} apply raised {type(exc).__name__}") from exc
        _check_inputs(where, saved)
        _compare(where, expected, actual)
        history.append((where, expected, actual, () if recycled else saved))

    for where, expected, actual, saved in history:
        _check_inputs("retained " + where, saved)
        _compare("retained " + where, expected, actual)
    for name, saved in buffers.items():
        _check_inputs("retained " + name, saved)
    return len(history)
