"""Standalone correctness checks for the shared-path trial."""

from random import Random

from trial import cases, direct, label, optimized, strong


def allowed(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for v in x:
            allowed(v, depth + 1)
    elif type(x) is str:
        assert x.isascii()
    elif type(x) is int:
        assert x.bit_length() <= 256
    else:
        assert x is None or type(x) in (bool, bytes)


def oracle(payload):
    tag, root, nodes, targets = payload

    def answer(i):
        path = []
        while i:
            i, op = nodes[i - 1]
            path.append(op)

        if tag == "drawing":
            # Apply the actual point transforms from leaf to root.
            def point(x, y):
                for a, b, c, d, u, v in path + [root]:
                    x, y = a * x + b * y + u, c * x + d * y + v
                return x, y

            u, v = point(0, 0)
            x, y = point(1, 0)
            s, t = point(0, 1)
            return x - u, s - u, y - v, t - v, u, v

        if tag == "draft":
            chars = list(root)
            for start, replacement in reversed(path):
                chars[start:start + len(replacement)] = replacement
            return "".join(chars)

        # A release time constrains the whole remaining suffix of the chain.
        elapsed = 0
        finish = root
        for release, duration in path:
            elapsed += duration
            finish = max(finish, release + elapsed)
        return max(finish, root + elapsed)

    return tuple(answer(i) for i in targets)


def verify(payload):
    allowed(payload)
    tag, _, nodes, wanted = payload
    assert tag in ("draft", "drawing", "jobs")
    assert all(0 <= parent < i for i, (parent, _) in enumerate(nodes, 1))
    assert all(0 <= target <= len(nodes) for target in wanted)
    expected = oracle(payload)
    held = []
    for solve in (strong, optimized, direct):
        got = solve(payload)
        allowed(got)
        assert got == expected and repr(got) == repr(expected)
        assert len(repr(got)) < 2**20
        held.append(got)
    return held, expected


def extras(seed):
    rng = Random(seed)
    for tag, root in (("draft", "0123456789"), ("drawing", (0, 1, -1, 0, 4, 2)),
                      ("jobs", 17)):
        yield tag, root, (), ()
        yield tag, root, (), (0, 0)
        nodes = []
        for i in range(48):
            if tag == "draft":
                op = rng.randrange(7), rng.choice(("abcd", "XY", ""))
            elif tag == "drawing":
                op = rng.choice(((0, 1, 1, 0, 31, -8), (-1, 0, 0, 1, -5, 1)))
            else:
                op = rng.randrange(200), rng.randrange(8)
            nodes.append((rng.randrange(i + 1), op))
        for wanted in ((48,), (0, 48, 13, 48, 1, 13), (47,) * 80,
                       tuple(range(48, -1, -1)), tuple(range(2, 49, 2))):
            yield tag, root, tuple(nodes), wanted
    chain = tuple((i, (i % 3, 1)) for i in range(1200))
    yield "jobs", 0, chain, (1200, 1175, 0, 1200)


def main():
    names = label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    saved = []
    previous = {}
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("first", "second", "third", "adverse")
        assert cases(seed) == data and len(repr(data)) < 2**20
        for key, payload in data.items():
            assert payload != previous.get(key)
            saved.append(verify(payload))
        previous = data
        for payload in extras(seed):
            saved.append(verify(payload))
    assert all(got == expected for held, expected in saved for got in held)
    print("Shared-path checks passed")


if __name__ == "__main__":
    main()
