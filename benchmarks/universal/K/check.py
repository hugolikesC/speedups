"""Check generated records against direct execution and exact dictionary reuse."""

from hashlib import sha256
from math import prod

from cases import cases


def identities(value):
    # Fixed dictionary field names are schema, not freshly generated data.
    if type(value) in (list, dict, tuple, str, bytes):
        yield id(value)
    if type(value) in (list, tuple, dict):
        children = value.values() if type(value) is dict else value
        for child in children:
            yield from identities(child)


def hours_mask(row):
    def minutes(text):
        h, m = map(int, text.split(":"))
        assert text == f"{h:02d}:{m:02d}" and 0 <= h < 24 and m in (0, 15, 30, 45)
        return h * 60 + m

    days = row.split("|")
    assert len(days) == 7
    bits = 0
    for d, day in enumerate(days):
        if day != "-":
            for span in day.split(","):
                start, stop = map(minutes, span.split("-"))
                assert start % 15 == stop % 15 == 0 and 0 <= start < stop <= 1440
                for t in range(start, stop, 15):
                    bits |= 1 << (d * 96 + t // 15)
    return bits


def parcel_boundaries(fn, key):
    row = {"id": "sample", "zone": "01", "days": 1, "cm": [20, 25, 40], "grams": 50}
    assert key(row) == ("01", 1, 8) and fn(row) == (1589, 0)
    assert fn(dict(row, grams=4001)) == (1744, 1)
    assert fn(dict(row, cm=[20, 25, 41])) == (1744, 1)
    assert fn(dict(row, zone="08", days=2)) == (1268, 2)  # Equal prices
    assert fn(dict(row, grams=9000)) == (2491, 1)
    assert fn(dict(row, grams=9001)) is None


def verify(seed):
    specs = list(cases(seed))
    assert [s[0] for s in specs] == ["k-opening-hours", "k-parcel-rates", "k-packet-index"]
    digest = sha256()
    for (name, fn, make, key), size in zip(specs, (480, 576, 3072)):
        assert callable(fn) and callable(make)
        items = make()
        copy = make()
        assert type(items) is type(copy) is list and len(items) == size and items == copy
        objects = [*identities(items), *identities(copy)]
        assert len(objects) == len(set(objects))
        expected = [fn(x) for x in items]
        if name == "k-parcel-rates":
            parcel_boundaries(fn, key)
        else:
            assert key is None

        cache = {}
        for i, (x, answer) in enumerate(zip(copy, expected)):
            k = key(x) if key is not None else x
            if k not in cache:
                cache[k] = fn(x)
            assert cache[k] == answer and type(cache[k]) is type(answer)
            if name == "k-opening-hours":
                assert type(answer) is int and answer == hours_mask(x)
            elif name == "k-parcel-rates":
                units = max(-(-x["grams"] // 500), -(-prod(x["cm"]) // 2500))
                assert k == (x["zone"], x["days"], units)
                if answer is not None:
                    assert type(answer) is tuple and len(answer) == 2
                    assert all(type(v) is int for v in answer)
            else:
                assert type(x) is bytes and len(x) == 1032
                assert answer[0] == (expected[0][0] + i - i // 53) % (1 << 32)
                assert answer == (int.from_bytes(x[:4], "big"),
                                  int.from_bytes(x[4:6], "big", signed=True),
                                  int.from_bytes(x[6:8], "big"))
                if i:
                    assert (x == copy[i - 1]) == (i % 53 == 0)
            digest.update(x if type(x) is bytes else repr(x).encode())
            digest.update(repr(answer).encode())
        assert items == copy == make()
        assert 1 < len(cache) < len(items)
        if name == "k-packet-index":
            assert len(cache) == 3015
        print(name, len(items), "items,", len(cache), "distinct keys")
    return digest.hexdigest()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    first = verify(7)
    assert verify(41) != first
    assert verify(7) == first
    print("Checks passed.", first)
