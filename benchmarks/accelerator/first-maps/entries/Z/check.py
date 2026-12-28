"""Independent order checks and batch comparisons for the carton catalog."""

import application


def verify_order(row, result):
    site, product, pack, *quantities = row.split("|")
    assert site.startswith("WH") and product.startswith("SKU")
    assert len(quantities) == 3
    packs, units = map(int, pack.split("x"))
    assert 1 <= packs <= 99 and 1 <= units <= 99
    size = packs * units
    totals = []
    for text in quantities:
        cartons, bundles, loose = map(int, text.split(":"))
        assert 0 <= cartons <= 9999 and 0 <= bundles < packs and 0 <= loose < units
        assert text == f"{cartons:04d}:{bundles:02d}:{loose:02d}"
        totals.append((cartons * packs + bundles) * units + loose)
    stock, minimum, target = totals
    assert minimum <= target
    if stock >= minimum:
        assert result == 0
    else:
        # The order reaches the target and removing one carton misses it.
        assert result > 0
        assert stock + (result - 1) * size < target <= stock + result * size


def check_batch(items, expected=None):
    plain = tuple(map(application.convert, items))
    if expected is not None:
        assert plain == expected
    result = application.fast(items)
    assert type(result) is tuple and result == plain
    assert all(type(r) is int and 0 <= r < 2**62 for r in plain)
    assert all(type(r) is int for r in result)
    return result


def hand():
    # Six packs of twelve give 72 units per carton. In the first row,
    # stock is 1049, the minimum is 1056 and the target is 1806.
    # Ten cartons leave 37 units missing, so eleven are required.
    prefix = "WH03|SKU000000004120|06x12|"
    rows = (
        prefix + "0014:03:05|0014:04:00|0025:00:06",
        prefix + "0014:04:00|0014:04:00|0025:00:06",
        prefix + "0014:04:01|0014:04:00|0025:00:06",
        prefix + "0014:04:00|0014:04:01|0014:04:02",
        prefix + "0000:00:00|0000:00:01|0002:00:00",
        prefix + "0009:05:11|0010:00:00|0019:05:11",
        prefix + "0009:00:11|0010:00:00|0019:01:00",
        prefix + "0009:01:00|0010:00:00|0019:00:11",
    )
    expected = (11, 0, 0, 1, 2, 10, 11, 10)
    check_batch(rows, expected)
    check_batch(rows[::-1] + rows, expected[::-1] + expected)
    check_batch((rows[0],) * 17, (11,) * 17)


def generated(seed):
    for n in (0, 1, 3, 256, 257, 8192):
        rows = application.unique(seed, n)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == application.unique(seed, n)
        assert all(type(s) is str and 1 <= len(s) <= 96
                   and s.isascii() and s.isprintable() for s in rows)
        orders = check_batch(rows)
        for row, order in zip(rows, orders):
            verify_order(row, order)
    check_batch(rows[1::2] + rows[::2], orders[1::2] + orders[::2])
    return rows


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand()
    first, second = generated(1), generated(2)
    assert first != second
    mixed = second[::101] + first[::73] + second[::101] + first[1:10]
    check_batch(mixed)
    check_batch(mixed[::-1])
    check_batch((), ())


if __name__ == "__main__":
    main()
