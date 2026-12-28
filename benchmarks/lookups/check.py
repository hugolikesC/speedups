"""Check the generated ranges and two independent rules for the leftmost minimum."""

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re


def require(ok, where):
    if not ok:
        raise AssertionError(where)


def direct(values, left, right):
    if left == right:
        return None, None
    i = min(range(left, right), key=values.__getitem__)
    return values[i], i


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
        values, requests = sample
        n = len(values)
        require(type(values) is tuple and 1024 <= n <= 16_384, name)
        require(all(type(x) is int and -10**9 <= x <= 10**9 for x in values), name)
        require(type(requests) is list and 64 <= len(requests) <= 100, name)
        total = 0
        tie = empty = duplicate = blank = False
        digest.update(ascii((name, values)).encode("ascii"))
        for request in requests:
            require(type(request) is tuple and len(request) <= 80, name)
            blank |= not request
            answer = []
            for interval in request:
                require(type(interval) is tuple and len(interval) == 2, name)
                left, right = interval
                require(type(left) is type(right) is int and 0 <= left <= right <= n, name)
                total += right - left
                got = direct(values, left, right)
                if left == right:
                    empty = True
                    require(got == (None, None), name)
                else:
                    value = min(values[left:right])
                    pos = values.index(value, left, right)
                    require(got == (value, pos), name)
                    tie |= right == left + 2 and values[left] == values[left + 1]
                answer.append(got)
            duplicate |= len(set(request)) < len(request)
            digest.update(ascii((request, tuple(answer))).encode("ascii"))
        require(100_000 <= total <= 5_000_000 and tie and empty and duplicate and blank, name)
    return digest.hexdigest()


def main():
    values = (-10**9, 10**9, 7, 7, -10**9)
    ranges = ((1, 4), (2, 5), (0, 0), (5, 5), (1, 4))
    saved = tuple(direct(values, *window) for window in ranges)
    require(direct(values, 0, 5) == (-10**9, 0), "leftmost endpoint")
    require(saved == ((7, 2), (-10**9, 4), (None, None), (None, None), (7, 2)), "slices")
    first = replay(346121)
    second = replay(680213)
    require(first != second, "seed variation")
    print("OK", first, second)


if __name__ == "__main__":
    main()
