"""Check complete catalog replies and demonstrate a bounded notice proof."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("Expected a Python module")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def convert_one(tag, record):
    if tag == "kits":
        total = 0
        for grams in record:
            total += grams
        return total
    if tag == "rgb":
        digits = "0123456789abcdef"
        color = ""
        for channel in record:
            color += digits[channel >> 4] + digits[channel & 15]
        return color
    if tag == "notices":
        text = ""
        for i, fragment in enumerate(record):
            if i:
                text += " "
            text += fragment
        return text
    raise ValueError(tag)


def reference(payload):
    tag, records, rows = payload
    return tuple(tuple(convert_one(tag, records[i]) for i in row) for row in rows)


def equal_notice(records, budget):
    """Charge for each record, fragment and ASCII character before joining."""
    budget -= len(records)
    if budget < 0:
        return None
    first = None
    for record in records:
        budget -= len(record)
        if budget < 0:
            return None
        budget -= sum(map(len, record))
        if budget < 0:
            return None
        value = " ".join(record)
        if first is None:
            first = value
        elif value != first:
            return None
    return first


def bounded_notices(payload):
    """Try a streaming equality proof, then fall back to requested IDs."""
    _, records, rows = payload
    widths = {len(row) for row in rows}
    common = equal_notice(records, sum(widths))
    if common is not None:
        blocks = {width: (common,) * width for width in widths}
        return tuple(blocks[len(row)] for row in rows)

    table = {}
    output = []
    for row in rows:
        line = []
        for index in row:
            if index not in table:
                table[index] = " ".join(records[index])
            line.append(table[index])
        output.append(tuple(line))
    return tuple(output)


def check_reply(label, expected, actual):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((label, "outer tuple"))
    for r, (want, got) in enumerate(zip(expected, actual)):
        if type(got) is not tuple or len(got) != len(want):
            raise AssertionError((label, "row", r))
        for c, (a, b) in enumerate(zip(want, got)):
            if type(a) is not type(b) or a != b:
                raise AssertionError((label, r, c, a, b, type(a), type(b)))


def verify(methods, name, payload):
    expected = reference(payload)
    results = {}
    for fn in methods:
        if fn is bounded_notices and payload[0] != "notices":
            continue
        actual = fn(payload)
        check_reply((name, fn.__name__), expected, actual)
        results[fn.__name__] = actual
    return expected, results


def recheck(saved):
    for name, (expected, results) in saved.items():
        for method, reply in results.items():
            check_reply(("retained", name, method), expected, reply)


def slot_histories():
    # Every ordered pair of binary rows of width five sharing the second ID.
    catalogs = (
        ("kits", ((3, 7), (1,))),
        ("rgb", (bytes((15, 0, 255)), bytes((0, 1, 16)))),
        ("notices", (("On", "time"), ("Delayed",))),
    )
    for key in range(2):
        variants = tuple((a, key, b, c, d) for a, b, c, d in product(range(2), repeat=4))
        for left, right in product(variants, repeat=2):
            fresh = tuple(list(right))
            rows = (left, right, fresh, right, right, (), left, (key,), (key, key), left)
            for tag, records in catalogs:
                for size in (2, 2 * len(rows) + 1):
                    table = tuple(records[i % 2] for i in range(size))
                    yield (tag, size, left, right), (tag, table, rows)


def limits():
    for tag in ("notices", "kits", "rgb"):
        yield (tag, "no batches"), (tag, (), ())
        yield (tag, "empty rows"), (tag, (), ((), (), ()))

    rows = ((), (0,), (1, 0), (0, 1, 0), (1, 1, 1), (0, 0), (1,), ())
    for tag, records, changed in (
        ("notices", ((), ("",)), (("", "\0", ""), ("\x7f",))),
        ("kits", ((2**140, 1), (1 + 2**140,)), ((), (2**200, 0))),
        ("rgb", (bytes(3), bytes(3)), (bytes((0, 15, 255)), bytes((255, 16, 0)))),
    ):
        yield (tag, "equal"), (tag, records, rows)
        yield (tag, "changed"), (tag, changed, rows)
        yield (tag, "unused"), (tag, changed, ())
        yield (tag, "no positions"), (tag, changed, ((), ()))

    yield "partial proof", ("notices", (("ok",), ("z" * 128, "!")), ((0,) * 8,))
    yield "mismatch in proof", ("notices", (("x",), ("y",)), ((0, 1) * 16,))
    yield "fragment budget", ("notices", (("",) * 100, ("ok",)), ((1,) * 8,))


def boundary_jobs():
    # Both changes preserve every previously requested position.
    part = "x" * 4096
    records = (("OK",),) + tuple((str(i).zfill(2), part, part) for i in range(1, 64))
    singles = ((0,),) * 31
    yield "before empty", ("notices", records, singles)
    yield "after empty", ("notices", records, singles + ((),))

    messages = (("Track", "1"), ("Track 1",)) * 32
    rows = tuple(tuple((i + j) % 64 for j in range(1024)) for i in range(32))
    yield "before unused", ("notices", messages, rows)
    yield "after unused", ("notices", messages + (("Track", "1"),), rows)


def positions(reply):
    # Count positions once per live inner tuple object.
    return sum({id(row): len(row) for row in reply}.values())


def main(trial_path, improved_path):
    direct = load("batch_trial", trial_path).direct
    improved = load("batch_candidate", improved_path).improved
    methods = (direct, improved, bounded_notices)
    saved = {}
    for name, payload in limits():
        saved[name] = verify(methods, name, payload)
    print("Limit and changed-catalog cases", len(saved))

    pending = {}
    count = 0
    for name, payload in slot_histories():
        current = verify(methods, name, payload)
        recheck(pending)
        pending = {name: current}
        count += 1
    recheck(pending)
    print("Ordered slot histories", count)

    print("Case, direct positions, improved positions, bounded positions")
    for name, payload in boundary_jobs():
        saved[name] = verify(methods, name, payload)
        _, replies = saved[name]
        print(name, *(positions(replies[fn.__name__]) for fn in methods))
        if name == "after empty":
            # Source-derived cost for eagerly joining the unused records.
            unused = payload[1][1:]
            length = sum(sum(map(len, rec)) + len(rec) - 1 for rec in unused)
            print("Characters in unused notice results under eager conversion", length)

    for fn in methods:
        before = saved["before empty"][1][fn.__name__]
        after = saved["after empty"][1][fn.__name__]
        check_reply("append empty", before + ((),), after)
        before = saved["before unused"][1][fn.__name__]
        after = saved["after unused"][1][fn.__name__]
        check_reply("append unused", before, after)
    recheck(saved)
    print("PASS, complete typed replies and saved replies,", count + len(saved), "cases")


if __name__ == "__main__":
    if len(argv) != 3:
        raise SystemExit("Expected trial.py and improved.py")
    main(*argv[1:])
