"""Verify bounds, direct walks and independent binary powers of each symbol."""

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re


def require(ok, where):
    if not ok:
        raise AssertionError(where)


def integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi


def direct(spec, request):
    nexts, costs = spec
    q, runs = request
    total = 0
    for symbol, length in runs:
        for _ in range(length):
            total += costs[q][symbol]
            q = nexts[q][symbol]
    return q, total


def powers(spec, bits):
    nexts, costs = spec
    tables = []
    for symbol in range(len(nexts[0])):
        base = tuple((row[symbol], cost[symbol]) for row, cost in zip(nexts, costs))
        levels = [base]
        for _ in range(1, bits):
            prev = levels[-1]
            levels.append(tuple((prev[q][0], score + prev[q][1]) for q, score in prev))
        tables.append(levels)
    return tables


def compose(tables, request):
    q, runs = request
    total = 0
    for symbol, length in runs:
        bit = 0
        while length:
            if length & 1:
                q, delta = tables[symbol][bit][q]
                total += delta
            length >>= 1
            bit += 1
    return q, total


def replay(seed):
    source = spec_from_file_location("development", Path(__file__).with_name("development.py"))
    development = module_from_spec(source)
    source.loader.exec_module(development)
    profiles = development.cases(seed)
    require(type(profiles) is dict and len(profiles) == 6, "profile count")
    digest = sha256()
    for name, sample in profiles.items():
        require(type(name) is str and re.fullmatch("[a-z]+(?:-[a-z]+){1,2}", name), "label")
        require(type(sample) is tuple and len(sample) == 2, name)
        spec, requests = sample
        require(type(spec) is tuple and len(spec) == 2, name)
        states, symbols = len(spec[0]), len(spec[0][0])
        require(2 <= states <= 96 and 1 <= symbols <= 16, name)
        for table, lo, hi in ((spec[0], 0, states - 1), (spec[1], -10**9, 10**9)):
            require(type(table) is tuple and len(table) == states, name)
            for row in table:
                require(type(row) is tuple and len(row) == symbols, name)
                require(all(integer(x, lo, hi) for x in row), name)
        require(type(requests) is list and 64 <= len(requests) <= 100, name)
        starts = set()
        steps = longest = 0
        zero = False
        for request in requests:
            require(type(request) is tuple and len(request) == 2, name)
            q, runs = request
            require(integer(q, 0, states - 1) and type(runs) is tuple and len(runs) <= 64, name)
            starts.add(q)
            for entry in runs:
                require(type(entry) is tuple and len(entry) == 2, name)
                s, length = entry
                require(integer(s, 0, symbols - 1) and integer(length, 0, 2**63 - 1), name)
                zero |= length == 0
                steps += length
                longest = max(longest, length)
        require(len(starts) >= 2 and zero and 100_000 <= steps <= 1_000_000, name)
        tables = powers(spec, longest.bit_length())
        digest.update(ascii((name, spec)).encode("ascii"))
        for request in requests:
            answer = direct(spec, request)
            require(compose(tables, request) == answer, name)
            digest.update(ascii((request, answer)).encode("ascii"))
    return digest.hexdigest()


def main():
    t = powers((((1,), (0,)), ((10**9,), (-1,))), 63)
    length = 2**63 - 1
    answer = compose(t, (0, ((0, length),)))
    require(compose(t, (1, ((0, 0),))) == (1, 0), "zero run")
    require(answer == (1, (length // 2) * (10**9 - 1) + 10**9), "exact huge odd run")
    first = replay(346121)
    second = replay(680213)
    require(first != second, "seed variation")
    print("OK", first, second)


if __name__ == "__main__":
    main()
