"""Check roll products against a separate decimal rendering."""

import application


def _text(value):
    return (type(value) is str and 1 <= len(value) <= 120
            and value.isascii() and value.isprintable())


def _reference(item):
    ticket = str(item)
    assert len(ticket) == 15
    material = {"1": "Matte", "2": "Gloss", "3": "Kraft", "4": "Clear"}[ticket[0]]
    width = ticket[1:4].lstrip("0")
    height = ticket[4:7].lstrip("0")
    quantity = ticket[7:11].lstrip("0")
    length = str(int(quantity) * (int(height) + 2)).zfill(4)
    unit = "label" if quantity == "1" else "labels"
    if len(quantity) == 4:
        quantity = quantity[:1] + "," + quantity[1:]
    return (f"{material} {width} x {height} mm - {quantity} {unit} - "
            f"{length[:-3]}.{length[-3:]} m")


def _compare(items):
    expected = tuple(map(application.finish, map(application.prepare, items)))
    answers = application.fast(items)
    assert type(answers) is tuple and answers == expected
    assert all(map(_text, answers)) and all(map(_text, expected))
    return answers


def _hand():
    examples = (
        (303802510000042, "30380251000", "Kraft 38 x 25 mm - 1,000 labels - 27.000 m"),
        (102001001250000, "10200100125", "Matte 20 x 10 mm - 125 labels - 1.500 m"),
        (200100100019999, "20010010001", "Gloss 1 x 1 mm - 1 label - 0.003 m"),
        (499999999999999, "49999999999", "Clear 999 x 999 mm - 9,999 labels - 10008.999 m"),
    )
    for item, code, text in examples:
        assert application.prepare(item) == code
        assert application.finish(code) == _reference(item) == text
        assert _compare((item,))[0] == text
    # Same product, same width only, same height and count only, then a repeat.
    mix = (303802510000042, 303802510000043, 303805010000001,
           105002510000030, 303802510000042)
    assert _compare(mix) == tuple(map(_reference, mix))


def _series(seed):
    pool = tuple(map(application.prepare, application.make(seed, 8192, 8192)))
    assert len(pool) == len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (7, 3), (32, 1), (129, 17), (413, 97),
                 (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == n == len(set(items))
        assert items == application.make(seed, n, k)
        assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
        assert len({x % 10000 for x in items}) == n
        codes = tuple(map(application.prepare, items))
        assert len(set(codes)) == k and all(map(_text, codes))
        for i, code in enumerate(codes):
            assert code == pool[i % k] == str(items[i])[:-4]
        assert _compare(items) == tuple(map(_reference, items))
        _compare(items[1::2] + items[::2])
    return pool


def main():
    name = application.label()
    assert _text(name) and len(name) <= 60 and "|" not in name
    _hand()
    assert _series(1) != _series(2)
    a = application.make(1, 205, 29)
    b = application.make(2, 205, 29)
    assert a != b
    mixed = tuple(item for pair in zip(a, b[::-1]) for item in pair)
    retained = _compare(mixed)
    _compare((a[0],) * 60 + b + mixed[::-1] + a)
    assert retained == _compare(mixed)
    assert _compare(()) == ()


if __name__ == "__main__":
    main()
