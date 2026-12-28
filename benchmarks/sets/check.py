"""Check exact types, update bounds, ranks and tie order on the two development seeds."""

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re


def require(ok, where):
    if not ok:
        raise AssertionError(where)


def integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi


def ranked(values, k):
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def certify(values, k, answer):
    """Verify an ordered list and the cutoff against every omitted candidate."""
    require(type(answer) is tuple and len(answer) == k and len(set(answer)) == k, "IDs")
    require(all(integer(i, 0, len(values) - 1) for i in answer), "ID types")
    for a, b in zip(answer, answer[1:]):
        require(values[a] > values[b] or (values[a] == values[b] and a < b), "order")
    last = answer[-1]
    # Exactly k - 1 IDs must precede the last returned ID.
    cutoff = values[last]
    ahead = sum(v > cutoff or (v == cutoff and i < last) for i, v in enumerate(values))
    require(ahead + 1 == k, "cutoff")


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
        initial, k = spec
        n = len(initial)
        require(type(initial) is tuple and 2048 <= n <= 12_288 and integer(k, 1, min(n, 1024)), name)
        require(all(integer(v, -10**12, 10**12) for v in initial), name)
        require(type(requests) is list and 64 <= len(requests) <= 100, name)
        tie = len(set(initial)) < n
        total = 0
        changed = empty = False
        state = list(initial)
        digest.update(ascii((name, spec)).encode("ascii"))
        for request in requests:
            require(type(request) is tuple, name)
            total += len(request)
            empty |= not request
            seen = set()
            for entry in request:
                require(type(entry) is tuple and len(entry) == 2, name)
                i, value = entry
                require(integer(i, 0, n - 1) and i not in seen and integer(value, -10**12, 10**12), name)
                seen.add(i)
                changed |= state[i] != value
                state[i] = value
            answer = ranked(state, k)
            certify(state, k, answer)
            digest.update(ascii((request, answer)).encode("ascii"))
        require(total <= 160_000 and empty and changed and tie, name)
    return digest.hexdigest()


def main():
    small = [10**12, -10**12, 10**12, 10**12]
    saved = ranked(small, 2)
    small[0] = -10**12
    require(saved == (0, 2) and ranked(small, 2) == (2, 3), "old answer and tied cutoff")
    first = replay(346121)
    second = replay(680213)
    require(first != second, "seed variation")
    print("OK", first, second)


if __name__ == "__main__":
    main()
