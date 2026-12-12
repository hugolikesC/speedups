"""Independent byte and text references plus optional direct and dictionary timings."""

from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
from random import Random
import re
from statistics import median
from time import process_time_ns

if __package__:
    from .cases import cases
else:
    from cases import cases


def profiles(item):
    lines = list(StringIO(item[1].decode("utf-8-sig"), newline=None))
    body = "".join(lines).encode("utf-8")
    return len(body), len(lines), sha256(body).digest()


def endings(data):
    first, sep, _ = data.partition(b"\n")
    return (len(sep) + int(bool(sep) and first.endswith(b"\r")), data.endswith(b"\n"))


def previews(job):
    _, data, limit = job
    text = re.sub(r"\s+", " ", data.decode("utf-8").strip())
    if len(text) > limit:
        text = text[:limit-1].rstrip(" ") + "…"
    table = str.maketrans({"&": "&amp;", "<": "&lt;", ">": "&gt;",
                           '"': "&quot;", "'": "&#x27;"})
    return text.translate(table)


def tails(item):
    _, data, used = item
    indices = [i for i in range(used) if data[i]]
    return (indices[0], indices[-1] + 1) if indices else None


def direct(fn, items, key):
    return [fn(x) for x in items], len(items)


def reuse(fn, items, key):
    seen, answers, missing = {}, [], object()
    for item in items:
        k = item if key is None else key(item)
        value = seen.get(k, missing)
        if value is missing:
            value = seen[k] = fn(item)
        answers.append(value)
    return answers, len(seen)


def objects(value):
    if type(value) in (list, tuple):
        yield id(value)
        for child in value:
            yield from objects(child)
    elif type(value) in (str, bytes):
        yield id(value)


def same(a, b):
    if type(a) is not type(b) or a != b:
        return False
    if type(a) is tuple:
        return all(same(x, y) for x, y in zip(a, b))
    return a is None or type(a) in (int, bool, str, bytes)


def edges(name, fn, key):
    if name == "o-profiles":
        for raw in (b"", b"\xef\xbb\xbf", b"a\rb\r\nc\n", b"a\n\nb"):
            a, b = ("old", raw), ("new", raw)
            assert key(a) == key(b) and fn(a) == fn(b) == profiles(a)
    elif name == "o-endings":
        for raw in (b"", b"\r", b"\n", b"\r\nx\n", b"a\nb\r\n", b"one\ntwo"):
            assert same(fn(raw), endings(raw))
    elif name == "o-previews":
        text = " \tA & B\u2003<雪> 'x'\n".encode()
        a, b, c = ["one", text, 8], ["two", text, 8], ["one", text, 20]
        assert key(a) == key(b) != key(c)
        assert fn(a) == fn(b) == previews(a)
        assert fn(c) == previews(c) and fn(a) != fn(c)
    else:
        a, b, c = (1, b"\0x\0y", 3), (2, b"\0x\0z", 3), (3, b"\0x\0y", 4)
        assert key(a) == key(b) != key(c)
        assert fn(a) == fn(b) == (1, 2) and fn(c) == (1, 4)
        assert fn((4, b"\0\0x", 2)) is None and fn((5, b"x", 0)) is None


def measure(fn, make, key, expected, distinct):
    methods = [direct, reuse]
    samples = {method: [] for method in methods}
    rng = Random(309)
    for trial in range(8):
        rng.shuffle(methods)
        for method in methods:
            batch = make()  # Do not touch or hash these inputs before timing.
            start = process_time_ns()
            answers, calls = method(fn, batch, key)
            elapsed = process_time_ns() - start
            assert answers == expected
            assert calls == (distinct if method is reuse else len(batch))
            del answers, batch
            if trial:
                samples[method].append(elapsed / 1e6)
    print(f"  Median CPU ms   direct {median(samples[direct]):.4f}"
          f"   dictionary {median(samples[reuse]):.4f}")


def check(seed, timing):
    expected_cases = {"o-profiles": (profiles, 576), "o-endings": (endings, 2048),
                      "o-previews": (previews, 768), "o-tails": (tails, 768)}
    for name, fn, make, key in cases(seed):
        oracle, length = expected_cases.pop(name)
        items, copy = make(), make()
        assert type(items) is type(copy) is list and items == copy
        assert 16 <= len(items) == length <= 8192
        assert (key is None) == (name == "o-endings")
        identities = list(objects(items)) + list(objects(copy))
        assert len(identities) == len(set(identities))
        expected = [oracle(item) for item in items]
        keys = [key(item) for item in items] if key else items
        distinct = len(set(keys))
        if name == "o-profiles":
            phases = [len(set(keys[i:i+192])) for i in range(0, 576, 192)]
            assert phases == [8, 192, 24] and distinct == sum(phases)
        elif name == "o-endings":
            assert distinct == len(items)
        elif name == "o-previews":
            assert all(type(job) is list for job in items)
            assert distinct == 256 and len({x[1] for x in items}) == 128
        else:
            assert all(0 < n < len(data) == 2048 for _, data, n in items)
            assert expected.count(None) > 1 and distinct < len(items)
        for method, data, count in ((direct, items, len(items)), (reuse, copy, distinct)):
            answers, calls = method(fn, data, key)
            assert calls == count and len(answers) == len(expected)
            assert all(same(a, b) for a, b in zip(answers, expected))
        assert items == copy == make()
        edges(name, fn, key)
        size = sum(len(x) if key is None else len(x[1]) for x in items)
        print(name, len(items), "items,", distinct, "keys,", size, "payload bytes")
        if name == "o-tails":
            print("  Valid prefix bytes", sum(map(len, keys)), "empty spans", expected.count(None))
        if timing:
            measure(fn, make, key, expected, distinct)
    assert not expected_cases


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=41)
    parser.add_argument("--timings", action="store_true")
    args = parser.parse_args()
    check(args.seed, args.timings)
