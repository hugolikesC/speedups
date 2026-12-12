"""Black-box differential checks for stateful snapshot-to-JSON encoders."""

from copy import deepcopy
import json
import sys


def _oracle(table, values):
    rows = [[name, values[table[name]]] for name in sorted(table)]
    text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")


def _watch(table, values):
    # Pin the original references in order. Equality alone misses a switch
    # between True and 1, a copied child, or a reordered dictionary.
    marks = []
    pending = [table, values]
    while pending:
        box = pending.pop()
        if type(box) is dict:
            marks.append((box, tuple(box.items())))
            pending.extend(box.values())
        elif type(box) is list:
            marks.append((box, tuple(box)))
            pending.extend(box)
    return marks


def _verify(where, actual, expected, marks):
    if not isinstance(actual, bytes):
        raise AssertionError(f"{where} returned {type(actual).__name__}, expected bytes")
    if type(actual) is not bytes:
        actual = memoryview(actual).tobytes()
    if actual != expected:
        stop = min(len(actual), len(expected))
        i = next((i for i in range(stop) if actual[i] != expected[i]), stop)
        raise AssertionError(
            f"{where} differs at byte {i}, expected {expected[i:i+32]!r}, "
            f"got {actual[i:i+32]!r} (lengths {len(expected)} and {len(actual)})"
        )
    for box, before in marks:
        changed = len(box) != len(before)
        if type(box) is dict:
            changed |= any(k is not a or v is not b
                           for (k, v), (a, b) in zip(box.items(), before))
        else:
            changed |= any(x is not y for x, y in zip(box, before))
        if changed:
            raise AssertionError(f"{where} input changed")


def _payloads(send):
    send({}, {})
    send({}, {99: {"unused": [True, 0]}})
    send({"": 0}, {0: None})
    deep = -(10**18)
    for i in range(32):
        deep = [deep] if i % 2 else {"z": deep, "a": None}
    shared = ["", {}, [], 10**18, -(10**18)]
    values = [
        None, False, 0, True, 1, [], {}, "", [True, False], [1, 0],
        {"z": 1, "a": 2}, {"a": 2, "z": 1}, {"a": 2, "z": 1},
        {"a": 2, "z": 3}, [shared, shared], deep,
        "x" * 4096 + "A", "x" * 4096 + "B", "end\n",
    ]
    for version, value in enumerate(values):
        send({"same": version, "": 0, "z": 0}, {0: None, version: value})
    send({}, {})
    send({"same": 14, "copy": 14}, {14: deepcopy(values[14])})


def _unicode(send):
    # The pair and the scalar are distinct Python strings with identical
    # ASCII JSON. The middle name sorts strictly between them.
    pair, middle, scalar = "\ud800\udc00", "\ue000", "\U00010000"
    v = {0: 0, 1: 1, 2: 2}
    send({scalar: 2, middle: 1, pair: 0}, v)
    send({middle: 1, pair: 2, scalar: 0}, v)
    send({pair: 0, middle: 1}, v)
    send({scalar: 0, middle: 1}, v)
    send({"object": 3}, {3: {pair: False, scalar: 0}})
    send({"object": 4}, {4: {scalar: 0, pair: False}})
    send({"text": 5}, {5: pair})
    send({"text": 5}, {5: scalar})

    names = ("", "A", "a", "a\0", "aa", "\n", "\\n", '"', "/", "\\", " ",
             "\r\n", '"],["field",null]', "[],:{}", "2", "10", "02", "\u0080",
             "\x7f", "e\u0301", "\xe9", "\u2028\u2029", "\uffff", "\ud800",
             "\udfff", pair, middle, scalar, "\U0010ffff", "x" * 1024 + "\0",
             "".join(map(chr, range(32))))
    rows = {name: i for i, name in enumerate(names, 10)}
    payloads = {i: [i, name, {name: "'\u2603"}] for name, i in rows.items()}
    send(rows, payloads)
    send(dict(reversed(rows.items())), deepcopy(payloads))


def _interleave(stream):
    table = {"shared": 0}
    left = stream("left")
    left(table, {0: ["left"]})
    right = stream("right")
    right(table, {0: ["right"]})
    left(table, {0: ["left"]})
    right(table, {0: ["right"]})
    for send, label in ((left, "left"), (right, "right")):
        send({"shared": 0, "alias": 0}, {0: [label]})
        send({}, {})
        send({"shared": 0}, {0: [label]})


def _recycle(send):
    # Only the two caller-owned outer dicts are edited between calls.
    table, values = {}, {}
    send(table, values)
    values.update({1: {"x": 1, "y": 2}, 2: {"y": 2, "x": 1}})
    for version in (1, 2, 1):
        table["row"] = version
        send(table, values)
    values[1] = deepcopy(values[1])
    send(table, values)
    table["renamed"] = table.pop("row")
    send(table, values)
    table["row"] = table.pop("renamed")
    send(table, values)
    for step in range(1, 513):
        now = (step << 96) + 7
        before = (max(1, step - 37) << 96) + 7
        table.clear()
        values.clear()
        if step % 41:
            table.update({"current": now, "fixed": 0})
            if step % 3:
                table["duplicate"] = now
            if step % 5:
                table[f"return-{step % 7}"] = before
            values[0] = {"constant": [None, True]}
            for version in (now, before):
                number = version >> 96
                values[version] = [number, "v" * (number % 31)]
        send(table, values)
    table.clear()
    values.clear()


def _ranges(send):
    for power in (8, 16, 32, 64, 128, 256):
        for n in (power - 1, power, power + 1):
            names = [f"row-{i:03d}" for i in range(n)]
            base = dict(zip(names, range(n)))
            values = {i: i for i in range(n)}
            send(base, values)
            send(dict(reversed(base.items())), values)
            rotated = {k: (v + 1) % n for k, v in base.items()}
            send(rotated, values)
            token = n << 80
            extra = {token: "q" * n}
            for pos in (0, n // 2, n - 1):
                rotated = rotated | {names[pos]: token}
                send(rotated, values | extra)
            send({"moved": token}, extra)
            send({}, {})
            send(base, values)


def _lengths(send):
    # Include the LF in the byte budget. Change just the last row after
    # each resize, including when the first row spans a large prefix.
    overhead = len(b'[["a",""],["z",0]]\n')
    for size in (255, 256, 257, 4095, 4096, 4097, 65535, 65536, 65537):
        text = "x" * (size - overhead)
        send({"a": size, "z": 0}, {size: text, 0: 0})
        send({"z": 1, "a": size}, {1: 1, size: text})


def _walk():
    # Each ordered pair of the 64 states occurs exactly once, self-loops included.
    for a in range(64):
        yield a
        for b in range(a + 1, 64):
            yield a
            yield b
    yield 0


def _transitions(send):
    # All three nonnegative integer IDs have equal Python hashes.
    p = sys.hash_info.modulus
    options = (None, 0, p, 2 * p)
    payloads = {0: 0, p: False, 2 * p: None}
    for step, state in enumerate(_walk()):
        table = {}
        for name in ("a", "aa", "z"):
            state, digit = divmod(state, 4)
            if digit:
                table[name] = options[digit]
        if step % 2:
            table = dict(reversed(table.items()))
        send(table, {v: payloads[v] for v in table.values()})


def exercise(make):
    """Return the number of checked snapshots, or raise with the first failure."""
    archive = []

    def stream(label, reusable=False):
        try:
            encoder = make()
        except Exception as error:
            raise AssertionError(f"{label} factory raised {type(error).__name__}") from error
        step = 0

        def send(table, values):
            nonlocal step
            where = f"{label}[{step}]"
            step += 1
            expected = _oracle(table, values)
            marks = _watch(table, values)
            try:
                actual = encoder.encode(table, values)
            except Exception as error:
                raise AssertionError(f"{where} raised {type(error).__name__}") from error
            _verify(where, actual, expected, marks)
            if archive:
                _verify(*archive[-1])
            if reusable:
                marks = [(x, m) for x, m in marks if x is not table and x is not values]
            archive.append((where, actual, expected, marks))

        return send

    _payloads(stream("payloads"))
    _unicode(stream("unicode"))
    _interleave(stream)
    _recycle(stream("recycle", reusable=True))
    _ranges(stream("ranges"))
    _lengths(stream("lengths"))
    _transitions(stream("transitions"))
    for saved in archive:
        _verify(*saved)
    return len(archive)
