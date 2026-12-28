"""Independent tariff and interface checks."""

from workload import cases, compute, special


def _require(ok):
    if not ok:
        raise AssertionError("fare preview check failed")


class _Indexed:
    """Expose only a plain integer subscript to the single-row calculation."""

    def __init__(self, row):
        self.row = row

    def __getitem__(self, i):
        _require(type(i) is int and 0 <= i < 11)
        return self.row[i]

    def _invalid(self, *args):
        raise AssertionError("unexpected observation of a row")

    __iter__ = __len__ = __bool__ = __eq__ = __ne__ = __hash__ = _invalid


def _reference(row):
    _, _, _, rail, origin, destination, weekday, minute, cancelled, _, _ = row
    if cancelled:
        return (-1, -1)
    fare = 250
    if rail:
        peak = weekday and (minute in range(420, 570) or minute in range(960, 1110))
        prices = ((260, 330, 400, 470, 540, 600, 600, 600),
                  (310, 380, 450, 520, 590, 600, 600, 600))
        fare = prices[int(peak)][abs(origin - destination)]
    concession = next(c for c in range(0, 301, 10) if c * 2 >= fare)
    return fare, concession


def _verify(actual, expected):
    _require(type(actual) is tuple and actual == expected)
    for pair in actual:
        _require(type(pair) is tuple and len(pair) == 2)
        _require(all(type(x) is int for x in pair))


def _check(rows, requests):
    _require(type(rows) is tuple and 128 <= len(rows) <= 768)
    _require(type(requests) is tuple and not requests)
    for row in rows:
        _require(type(row) is tuple and len(row) == 11)
        _require(all(type(x) is int and -(2**30) <= x < 2**30 for x in row))
        _require(row[3] in (0, 1) and row[6] in (0, 1) and row[8] in (0, 1))
        _require(1 <= row[4] <= 8 and 1 <= row[5] <= 8 and 0 <= row[7] < 1440)
        _require(row[9] == -1 if row[8] else 0 <= row[9] < 1440)
    expected = tuple(map(_reference, rows))
    _verify(tuple(map(compute, rows)), expected)
    _verify(tuple(compute(_Indexed(r)) for r in rows), expected)
    result = special(rows, requests)
    _verify(result, expected)
    return result, expected


def _boundaries():
    records = []
    for minute in (0, 419, 420, 569, 570, 959, 960, 1109, 1110, 1439):
        for weekday in (0, 1):
            for gap in range(8):
                a, b = (8, 8 - gap) if gap % 2 else (1, gap + 1)
                for rail in (1, 0):
                    for cancelled in (0, 1):
                        prediction = -1 if cancelled else (minute + 5) % 1440
                        records.append((17, 5, 8, rail, a, b, weekday, minute,
                                        cancelled, prediction, 2))
    return tuple(records)


def check():
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        _require(type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse"))
        _require(jobs == cases(seed))
        for pair in jobs.values():
            _require(type(pair) is tuple and len(pair) == 2)
            saved.append(_check(*pair))
        ordinary, adverse = (pair[0] for pair in jobs.values())
        _require(len(ordinary) == 576)
        _require(tuple(ordinary[i * 48 + t] for t in range(48)
                       for i in range(12)) == adverse)
        changes = sum(compute(a) != compute(b) for a, b in zip(ordinary, ordinary[1:])
                      if a[0] == b[0])
        _require(changes == 5)
    _require(all(cases(1)[key] != cases(2)[key] for key in ("ordinary", "adverse")))
    saved.append(_check(_boundaries(), ()))
    for actual, expected in saved:
        _verify(actual, expected)
    print("ok", len(saved), "streams,", sum(len(x) for x, _ in saved), "fare quotes")


if __name__ == "__main__":
    check()
