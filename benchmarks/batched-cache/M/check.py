"""Check both generators and their semantics using independent calculations."""

import argparse
from bisect import bisect_left
from statistics import median
from time import perf_counter_ns

from cases import LINES, cases, connection, sort_belt


def _timetables():
    """Enumerate departures to build an explicit timetable."""
    tables = {}
    for i, (start, stop, base, peak, sunday) in enumerate(LINES):
        times = list(range(start, 540, peak))
        times.extend(range(540, 930, base))
        times.extend(range(930, 1140, peak))
        times.extend(range(1140, stop, base))
        tables["wd", i] = times
        tables["sa", i] = list(range(start + 30, stop, base + 5))
        tables["su", i] = list(range(start + 75, stop - 60, sunday)) if sunday else []
    return tables


def _next_departure(request, tables):
    arrivals = tables[request[:2], int(request[8:10])]
    arrival = int(request[3:7])
    i = bisect_left(arrivals, arrival + int(request[11:]))
    if i < len(arrivals) and arrivals[i] - arrival <= 35:
        return arrivals[i]
    return None


def _remainder(fields):
    r = 0
    for char in fields:
        if char != "-":
            r = (r * 10 + ord(char) - ord("0")) % 97
    return r


def _belt(ticket):
    assert len(ticket) == 21 and ticket.isascii()
    assert all(ticket[i] == "-" for i in (3, 5, 11, 18))
    assert ticket.replace("-", "").isdigit() and ticket[4] in "012"
    if _remainder(ticket[:18]) != int(ticket[19:]):
        return None
    if ticket[4] == "2" or int(ticket[6:11]) >= 18001:
        return b"M"
    return bytes((ord("SP"[int(ticket[4])]), ord(ticket[0])))


def _boundaries(tables):
    # Include walks at and beyond the waiting limit across a full service day.
    for (day, route) in tables:
        for minute in range(1440):
            walk = (0, 4, 6, 12, 35, 36)[minute % 6]
            request = f"{day}/{minute:04d}/{route:02d}/{walk:02d}"
            assert connection(request) == _next_departure(request, tables)
    assert connection("wd/0505/00/35") == 540
    assert connection("wd/0504/00/35") is None
    assert connection("wd/1364/00/01") is None
    assert connection("su/0600/02/06") is None

    for service, grams, belt in ((0, 18000, b"S3"), (1, 18000, b"P3"),
                                 (1, 18001, b"M"), (2, 100, b"M")):
        fields = f"312-{service}-{grams:05d}-123456"
        code = _remainder(fields)
        assert sort_belt(f"{fields}-{code:02d}") == belt
        assert sort_belt(f"{fields}-{(code + 1) % 97:02d}") is None
    for value in ("", "not a ticket", "wd/0900/99/06", "0" * 21, "９" * 13):
        assert connection(value) is None and sort_belt(value) is None


def _direct(evaluate, batches):
    return [[evaluate(request) for request in batch] for batch in batches]


def _measure(evaluate, batches):
    samples = []
    for _ in range(7):
        start = perf_counter_ns()
        answers = _direct(evaluate, iter(batches))
        samples.append(perf_counter_ns() - start)
        del answers
    return median(samples[2:]) / 1e6


def _check(seed, tables, timing):
    entries = list(cases(seed))
    assert [e[0] for e in entries] == ["m-transfer-windows", "m-parcel-sort"]
    for i, entry in enumerate(entries):
        assert type(entry) is tuple and len(entry) == 3
        name, evaluate, batches = entry
        assert type(name) is str and callable(evaluate)
        assert type(batches) is list and 5 <= len(batches) <= 100
        assert all(type(batch) is list and batch for batch in batches)
        assert len({id(batch) for batch in batches}) == len(batches)
        ids = [r for batch in batches for r in batch]
        assert all(type(r) is str for r in ids) and 300 <= len(ids) <= 4500
        expected = [_next_departure(r, tables) if i == 0 else _belt(r) for r in ids]
        assert None in expected and any(v is not None for v in expected)
        for requests, answers in ((ids, expected), (ids[::-1], expected[::-1])):
            for request, answer in zip(requests, answers):
                actual = evaluate(request)
                assert type(actual) is type(answer) and actual == answer, (name, request)

        within = sum(len(b) - len(set(b)) for b in batches)
        across = len(ids) - len(set(ids)) - within
        assert within > 0 and across > 0
        line = (f"{seed} {name}  {len(batches)} batches, {len(ids)} requests, "
                f"{len(set(ids))} IDs, {within} repeats within batches, "
                f"{across} revisits across batches")
        if timing:
            line += f", direct median {_measure(evaluate, batches):.3f} ms"
        print(line)

    again = list(cases(seed))
    assert len(again) == len(entries)
    for (name, _, original), (other, _, repeated) in zip(entries, again):
        assert name == other and original == repeated and original is not repeated
    return [e[2] for e in entries]


def main():
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--time", action="store_true", help="also time direct calls")
    args = parser.parse_args()
    tables = _timetables()
    _boundaries(tables)
    first = _check(131047, tables, args.time)
    second = _check(700823, tables, args.time)
    assert all(a != b for a, b in zip(first, second))
    print("All checks passed.")


if __name__ == "__main__":
    main()
