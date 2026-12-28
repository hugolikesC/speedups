"""Offline differential checks, including an import from an arbitrary path."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path


def load_trial():
    spec = spec_from_file_location("batch_trial", Path(__file__).with_name("trial.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def allowed(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for element in value:
            allowed(element, depth + 1)
    elif type(value) is str:
        assert value.isascii()
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert value is None or type(value) in (bytes, bool)


def convert(tag, record):
    if tag == "kits":
        grams = 0
        for part in record:
            grams += part
        return grams
    if tag == "rgb":
        return "".join(format(c, "02x") for c in record)
    assert tag == "notices"
    return "".join((" " if i else "") + word for i, word in enumerate(record))


def check(module, payload):
    allowed(payload)
    tag, source, rows = payload
    snapshot = repr(payload)
    assert len(snapshot) < 2**20
    expected = tuple(tuple(convert(tag, source[k]) for k in row) for row in rows)
    assert len(repr(expected)) < 2**20
    saved = []
    for run in (module.optimized, module.direct, module.strong):
        result = run(payload)
        allowed(result)
        assert result == expected and repr(payload) == snapshot
        saved.append((result, expected))
    return saved


def main():
    module = load_trial()
    labels = module.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    previous = None
    print("seed case slots uniform_rows uniform_slots scanned_slots indexed_slots")
    for seed in (1, 2):
        samples = module.cases(seed)
        assert type(samples) is dict and samples == module.cases(seed)
        assert tuple(samples) == ("first", "second", "third", "adverse")
        for name, payload in samples.items():
            assert previous is None or previous[name] != payload
            saved.extend(check(module, payload))
            rows = payload[2]
            assert all(rows)
            uniform = [r for r in rows if len(set(r)) == 1]
            scanned = sum(len(r) for r in rows if r[0] == r[-1] == r[len(r) // 2])
            n = sum(map(len, rows))
            u = sum(map(len, uniform))
            print(seed, name, n, len(uniform), u, scanned, n - u + len(uniform))
        previous = samples

    rows = tuple(r for n in range(7) for r in product(range(3), repeat=n))
    for tag, records in (
        ("kits", ((), (4, 11), (9,))),
        ("rgb", (b"\x00\x00\x00", b"\xff\x80\x00", b"\x0f\xab\x01")),
        ("notices", ((), ("A", "B"), ("", "end"))),
    ):
        saved.extend(check(module, (tag, (), ())))
        saved.extend(check(module, (tag, (), ((), ()))))
        saved.extend(check(module, (tag, records, rows)))
        saved.extend(check(module, (tag, records[::-1], rows[::-1])))

    # Equal large integer codes need not be the same object. A hidden edit
    # between matching first, middle and last positions still forces a gather.
    large = tuple(int("300") for _ in range(129))
    hidden = large[:31] + (1,) + large[32:]
    source = tuple((i, 1) for i in range(301))
    saved.extend(check(module, ("kits", source, (large, hidden, (), large))))
    del module
    assert all(reply == expected for reply, expected in saved)
    print("Passed both seeds, all", len(rows), "short rows per catalog and retained outputs.")


if __name__ == "__main__":
    main()
