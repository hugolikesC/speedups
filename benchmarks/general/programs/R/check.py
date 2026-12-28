"""Check exact byte sequences and report logical translation volumes."""

from collections import OrderedDict
from random import Random
import random

import trial


def require(ok, label):
    if not ok:
        raise AssertionError(label)


def plain(value, depth=0):
    if type(value) is tuple:
        return depth < 12 and all(plain(item, depth + 1) for item in value)
    if type(value) is str:
        return value.isascii()
    if type(value) is int:
        return abs(value).bit_length() <= 256
    return type(value) in (bytes, bool) or value is None


def scalar(kind, source, commands):
    """Literal application rules without lookup tables or composition."""
    for op in commands:
        if kind == "keys":
            a, b = op
            source = bytes(b if x == a else a if x == b else x for x in source)
        elif kind == "stock":
            source = bytes(min(255, max(0, x + op)) for x in source)
        else:
            trigger, toggle = op
            source = bytes(x ^ (1 << toggle) if (x >> trigger) & 1 else x
                           for x in source)
    return source


def verify(payload):
    kind, source, script, edits = payload
    commands = list(script)
    expected = [scalar(kind, source, commands)]
    for slot, command in edits:
        require(type(slot) is int and 0 <= slot < len(script), "edit range")
        commands[slot] = command
        expected.append(scalar(kind, source, commands))
    replies = []
    for method in (trial.optimized, trial.strong, trial.direct, trial.optimized):
        result = method(payload)
        require(type(result) is tuple and all(type(x) is bytes for x in result), "types")
        require(result == tuple(expected), (kind, len(source), len(script), method.__name__))
        replies.append(result)
    require(all(x == tuple(expected) for x in replies), "retained replies")
    return replies[0]


def volumes(payload):
    """Sum input lengths to bytes.translate for the generated, non-noop edits."""
    _, source, script, edits = payload
    n, length, q = len(script), len(source), len(edits)
    height = (n - 1).bit_length()
    setup = 256 * ((1 << height) - 1)
    direct = (q + 1) * n * length
    strong = setup + 256 * height * q + (q + 1) * length
    # All examples have a short source. Rightward moves extend an applied
    # prefix. Leftward moves extend a suffix over the full byte alphabet.
    require(0 < length <= 256, "short examples")
    cursor = 0
    optimized = 256 * (n - 1) + 2 * length
    fallback = None
    for t, (slot, _) in enumerate(edits):
        if abs(slot - cursor) > 2 * height:
            fallback = t + 1
            optimized += setup + 256 * height * (q - t - 1) + (q - t) * length
            break
        optimized += abs(slot - cursor) * (length if slot > cursor else 256)
        optimized += 2 * length
        cursor = slot

    resident = OrderedDict()
    misses = 0
    for cmd in script + tuple(cmd for _, cmd in edits):
        if cmd in resident:
            resident.move_to_end(cmd)
        else:
            misses += 1
            if len(resident) == 64:
                resident.popitem(last=False)
            resident[cmd] = None
    _, _, _, resolve, _ = trial._setup(payload)
    for _, command in edits:
        resolve(command)
    require(resolve.cache_info().misses == misses, "cache builds")
    return n + q, misses, direct, strong, optimized, fallback


def examples():
    labels = trial.label()
    require(type(labels) is tuple and len(set(labels)) == len(labels) == 4, "labels")
    require(all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels), "text")
    print("seed case   table-probes builds direct-bytes strong-bytes optimized-bytes fallback-edit")
    previous = {}
    for seed in (1, 2):
        state = random.getstate()
        cases = trial.cases(seed)
        require(type(cases) is dict and list(cases) == ["first", "second", "third", "adverse"],
                "case order")
        require(cases == trial.cases(seed) and state == random.getstate(), "local seed")
        for name, payload in cases.items():
            require(plain(payload) and len(repr(payload)) < 2 ** 20, "input")
            result = verify(payload)
            require(plain(result) and len(repr(result)) < 2 ** 20, "output")
            require(result != previous.get(name) and len(set(result)) > 1, "variation")
            previous[name] = result
            # These scripts have unique table semantics per allowed descriptor.
            current = list(payload[2])
            for pos, op in payload[3]:
                require(current[pos] != op, "example changes a command")
                current[pos] = op
            print(seed, name, *volumes(payload))


def edges():
    # A hidden intermediate edit must be visible after removing a later clamp.
    hidden = ("stock", b"\x04", (20, -255, 1), ((0, 1), (1, 0)))
    require(verify(hidden) == (b"\x01", b"\x01", b"\x06"), "hidden change")
    verify(("keys", b"", (), ()))
    verify(("stock", b"start", (), ()))
    verify(("keys", b"ABC", (b"AB", b"BC"), ((0, b"BA"), (1, b"AC"), (0, b"CC"))))
    # Directly expose the entire alphabet, including noninvertible commands.
    for kind, commands in (
        ("stock", tuple(range(-255, 256))),
        ("layers", tuple((i, j) for i in range(8) for j in range(8))),
        ("keys", tuple(bytes((i, (i + 1) % 256)) for i in range(256))),
    ):
        verify((kind, bytes(range(256)), commands[:1], tuple((0, op) for op in commands[1:])))
    for seed in (1, 2):
        rng = Random(seed)
        domain = {
            "keys": (b"AB", b"BA", b"BC", b"\x00\xff", b"AA"),
            "stock": (-255, -1, 0, 1, 18, 255),
            "layers": tuple((i, j) for i in range(8) for j in range(8)),
        }
        for kind, choices in domain.items():
            for n, size in ((1, 0), (2, 3), (5, 255), (17, 256), (23, 257), (33, 519)):
                script = tuple(rng.choice(choices) for _ in range(n))
                source = (bytes(range(256)) * 3)[:size]
                slots = [0, min(n - 1, 2 * (n - 1).bit_length()), 0, n - 1, 0]
                slots.extend(rng.randrange(n) for _ in range(9))
                edits = tuple((i, rng.choice(choices)) for i in slots)
                verify((kind, source, script, edits))


if __name__ == "__main__":
    examples()
    edges()
    print("All snapshots match the scalar rules.")
