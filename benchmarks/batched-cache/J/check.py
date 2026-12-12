"""Independent calendar and rational-arithmetic checks of both streams."""
from datetime import date
from fractions import Fraction
from math import ceil, prod

from cases import billable_grams, billing_date, cases


def open_days(year, month):
    days = []
    for day in range(1, 32):
        try:
            value = date(year, month, day)
        except ValueError:
            break
        if value.isoweekday() <= 5:
            days.append(day)
    return days


def scheduled(year, month, anchor, days):
    chosen = next((d for d in days if d >= anchor), days[-1])
    return int(f"{year:04d}{month:02d}{chosen:02d}")


def date_reference(request):
    period, anchor = request.split("/")
    year, month = map(int, period.split("-"))
    return scheduled(year, month, int(anchor), open_days(year, month))


def weight_reference(request):
    grams, *sides = map(int, request.split("/"))
    if len(sides) != 3 or grams <= 0 or min(sides) <= 0 or max(sides) > 1000:
        return None
    weight_kg = Fraction(grams, 1000)
    volume_cm3 = Fraction(prod(sides), 1000)
    volume_kg = volume_cm3 / 5000
    units = ceil(2 * max(weight_kg, volume_kg))
    return 500 * units if units <= 63 else None


def compare(got, expected):
    assert type(got) is type(expected) and got == expected, (got, expected)


def boundaries():
    # Enumerate one Gregorian cycle, including leap and non-leap centuries.
    for year in range(2000, 2400):
        for month in range(1, 13):
            days = open_days(year, month)
            for anchor in range(1, 32):
                key = f"{year:04d}-{month:02d}/{anchor:02d}"
                compare(billing_date(key), scheduled(year, month, anchor, days))

    # Straddle each half-kilogram boundary by changing either mass or volume.
    for step in range(1, 65):
        for offset in (-1, 0, 1):
            for key in (f"{step * 500 + offset}/10/10/10",
                        f"1/1000/250/{step * 10 + offset}"):
                compare(billable_grams(key), weight_reference(key))
    for key in ("1/1001/1/1", "0/1/2/3", "1/1/0/1", "-1/1/2/3", "bad"):
        compare(billable_grams(key), None)
    for key in ("2024-02/00", "2023-13/01", "2024-04/32", "bad"):
        compare(billing_date(key), None)


def check_streams(seed):
    streams = list(cases(seed))
    assert all(type(row) is tuple and len(row) == 3 for row in streams)
    assert [row[0] for row in streams] == ["j-billing", "j-parcels"]
    total = 0
    for (name, evaluate, batches), oracle in zip(streams, (date_reference, weight_reference)):
        assert type(name) is str and type(batches) is list and 5 <= len(batches) <= 100
        assert all(type(batch) is list and batch for batch in batches)
        assert len(set(map(id, batches))) == len(batches)
        ids = [key for batch in batches for key in batch]
        assert all(type(key) is str for key in ids) and 300 <= len(ids) <= 4500
        answers = [evaluate(key) for key in ids]
        for key, answer in zip(ids, answers):
            compare(answer, oracle(key))
        for key, answer in zip(reversed(ids), reversed(answers)):
            compare(evaluate(key), answer)
        if name == "j-billing":
            assert len(batches) == 72 and len(set(ids)) * 2 < len(ids)
            # The same branch reappears one month later with two columns shared.
            for page, following in zip(batches, batches[6:]):
                assert page[1::3] == following[0::3]
                assert page[2::3] == following[1::3]
        else:
            assert len(batches) == 50 and None in answers
            unique = len(set(ids))
            assert unique < len(ids) and 5 * unique > 4 * len(ids)
        total += len(ids)
    assert streams == list(cases(seed))
    return total


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable all assertions")
    boundaries()
    count = sum(check_streams(seed) for seed in (131047, 700823))
    print(f"Passed {count} requests across both seeds, a 400-year calendar cycle and parcel boundaries.")
