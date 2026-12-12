"""Check the synthetic grid using only request data and the pure evaluator."""
from collections import OrderedDict
from itertools import chain

from grid import cases


NAMES = (
    "q-below-single", "q-fit-single", "q-over-single", "q-over-lap",
    "q-over-wide", "q-over-gaps", "q-pulse-single", "q-pulse-lap",
    "q-cold-bursts", "q-cold-only",
)


def require(test, detail):
    if not test:
        raise AssertionError(detail)


def number(key, evaluate):
    require(type(key) is str and len(key) == 5, "ID shape")
    result = 0
    for char in key:
        digit = ord(char) - ord("0")
        require(0 <= digit < 10, "nondecimal ID")
        result = result * 10 + digit
    actual = evaluate(key)
    require(type(actual) is int and actual == result, "incorrect ID conversion")
    return result


def peak(batches, k):
    """Peak union of incoming LRU keys and current IDs, with no cached answers."""
    recent = OrderedDict()
    p = 0
    for row in batches:
        new = sum(x not in recent for x in set(row))
        p = max(p, len(recent) + new)
        for x in row:
            recent[x] = None
            recent.move_to_end(x)
            if len(recent) > k:
                recent.popitem(last=False)
    return p


def flat(rows):
    return list(chain.from_iterable(rows))


def check(k):
    original = list(cases(k))
    require(tuple(name for name, _, _ in original) == NAMES, "case names or order")
    require(original == list(cases(k)), "unstable generation")
    seen_lists = set()
    labels = {}
    peaks = (k - 1, k, k + 1, k + 1, k + 1, k + 1,
             k + 1, k + 1, 2 * k + 1, 2 * k + 1)
    for (name, evaluate, batches), p in zip(original, peaks):
        require(type(batches) is list and batches, name)
        for row in chain((batches,), batches):
            require(type(row) is list and id(row) not in seen_lists, "shared or non-list input")
            seen_lists.add(id(row))
        ids = flat(batches)
        require(0 < len(ids) <= 6000, name)
        require(len({id(key) for key in ids}) == len(ids), "reused string object")
        require(peak(batches, k) == p, (k, name, "peak"))
        labels[name] = [[number(key, evaluate) for key in row] for row in batches]

    laps, rounds = 4096 // k, 1024 // k
    for name, width in zip(NAMES[:3], (k - 1, k, k + 1)):
        rows = labels[name]
        require(all(len(row) == 1 for row in rows), name)
        require(flat(rows) == list(range(width)) * laps, name)
    over = labels["q-over-lap"]
    require(over == [list(range(k + 1))] * laps, "lap boundaries")
    wide = labels["q-over-wide"]
    require(wide == [flat(over[:laps // 2])] * 2, "wide boundaries")
    gaps = labels["q-over-gaps"]
    require(gaps == [[]] + ([over[0]] + [[]] * (k // 4)) * laps, "empty boundaries")

    pulse = labels["q-pulse-lap"]
    hot = list(range(k))
    expected = []
    for outsider in range(k, k + rounds):
        expected.extend((hot, hot, [outsider] + hot, hot))
    require(pulse == expected, "outsider cadence")
    single = labels["q-pulse-single"]
    require(all(len(row) == 1 for row in single) and flat(single) == flat(pulse), "pulse order")

    bursts = labels["q-cold-bursts"]
    require(bursts[0] == hot, "initial hot set")
    require(list(map(len, bursts[1::2])) == [k - 1, k, k + 1] * rounds, "burst widths")
    require(flat(bursts[1::2]) == list(range(k, k + 3072)), "cold burst reuse")
    require(bursts[2::2] == [[k - 1, 0, k - 1]] * (3 * rounds), "hot probes")
    cold = labels["q-cold-only"]
    require(list(map(len, cold)) == [1, k - 1, k, k + 1, k // 2, k // 2] * rounds,
            "cold widths")
    require(flat(cold) == list(range(4096 + rounds)), "cold stream reuse")


def main():
    for k in (16, 64, 256, 1024):
        check(k)
    for k in (True, 16.0, 0, 15, 1025, None):
        try:
            list(cases(k))
        except ValueError:
            continue
        raise AssertionError("invalid capacity accepted")
    print("Passed 10 streams at each of 4 capacities and rejected 6 invalid capacities.")


if __name__ == "__main__":
    main()
