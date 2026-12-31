"""Check file, request and menu structure without evaluating the queries."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n, q)
    data, requests = batch
    assert type(data) is bytes and len(data) == n
    assert type(requests) is tuple and len(requests) == q
    assert data.isascii()

    # The last card can end inside a title, label or divider.
    cuts = [0]
    for card in data.split(b"\n\n")[:-1]:
        title, *lines = card.split(b"\n")
        assert title and b" + " not in title
        assert 3 <= len(lines) <= 6
        names = set()
        for line in lines:
            name, extra = line.split(b" + ")
            assert name and extra and name not in names
            names.add(name)
        cuts.append(cuts[-1] + len(card) + 2)
    if cuts[-1] < n:
        cuts.append(n)
    offsets = {pos: i for i, pos in enumerate(cuts)}

    for query in requests:
        assert type(query) is tuple and len(query) == 3
        l, r, word = query
        assert type(l) is int and type(r) is int and 0 <= l < r <= n
        assert type(word) is bytes and 1 <= len(word) <= 64
        assert l in offsets and r in offsets
        assert (l, r) == (0, n) or 1 <= offsets[r] - offsets[l] <= 5

    if q >= 30:
        assert len({len(word) for _, _, word in requests}) > 1
    if n >= 3000 and q >= 700:
        spans = {offsets[r] - offsets[l] for l, r, _ in requests}
        assert 1 in spans and len(cuts) - 1 in spans
        assert any(2 <= span <= 5 for span in spans)
    return data


if __name__ == "__main__":
    seeds = (1, 2, 17, 35)
    for n, q in ((1, 0), (1, 4), (2, 1), (127, 30), (192, 97), (3000, 700)):
        samples = tuple(check(seed, n, q) for seed in seeds)
        if n >= 127:
            assert len(set(samples)) == len(seeds)
    print("Checks passed.")
