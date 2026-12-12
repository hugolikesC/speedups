"""Independent history-based checks, using generated strings only."""
from itertools import product

from examples import compare, examples, repeated


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def history(k, batches):
    # Recover the incoming IDs directly from each prefix. Count a built-in
    # miss from distinct intervening IDs since the previous request.
    past, delayed, distances = [], [], []
    peak = 0
    for batch in batches:
        retained = list(dict.fromkeys(reversed(past)))[:k]
        peak = max(peak, len(set(retained).union(batch)))
        for i, key in enumerate(batch):
            if key not in retained and key not in batch[:i]:
                delayed.append(len(past) + 1)
            if key in past:
                gap = past[::-1].index(key)
                distances.append(len(set(past[len(past) - gap:])))
            else:
                distances.append(None)
            past.append(key)
    larger = tuple(i for i, d in enumerate(distances, 1) if d is None or d >= peak)
    return peak, tuple(delayed), larger


def check(k, batches):
    p, a, b = compare(k, batches)
    require((p, a, b) == history(k, batches), (k, batches))
    require(set(b) <= set(a), "a larger-cache miss was a delayed hit")
    count = sum(bool(batch) for batch in batches)
    bound = max(0, count - 1) * max(0, p - k)
    require(len(a) - len(b) <= bound, "gap bound")
    require(len(b) >= p and p * len(a) <= (p + bound) * len(b), "ratio bound")
    return p, a, b


def main():
    expected = [
        (2, (1, 2, 3), (1, 2)),
        (4, (1, 2, 3, 4, 5, 6), (1, 2, 3, 4, 6)),
        (4, (1, 2, 3, 4, 5, 6), (1, 2, 3, 4, 5, 6)),
    ]
    require([check(k, b) for _, k, b in examples()] == expected, "examples")
    check(1, [])
    check(2, [[], []])
    check(1, [[], ["a", "a", "b"], [], ["a"], []])
    checked = 0
    for n in range(1, 6):
        for word in product("abc", repeat=n):
            for cuts in range(1 << (n - 1)):
                batches = [[word[0]]]
                for i, key in enumerate(word[1:]):
                    if cuts & (1 << i):
                        batches.append([])
                    batches[-1].append(key)
                for k in (1, 2, 3, 4):
                    check(k, batches)
                    checked += 1

    for k, width, count in ((1, 2, 32), (2, 4, 5), (16, 17, 8), (64, 70, 5)):
        p, a, b = check(k, repeated(width, count))
        require(p == width == len(b), "permanent capacity")
        require(len(a) == p + (count - 1) * (p - k), "tight gap")
    print(f"OK. {checked} word, partition and capacity combinations plus examples and edge cases.")


if __name__ == "__main__":
    main()
