"""Run with python3 -B check.py. No timing or persistent cache."""

from random import Random
from struct import pack

import trial


def oracle(tag, page):
    if tag == "time":
        values = []
        for i in range(0, len(page), 2):
            minute = page[i] + 256 * page[i + 1]
            values.append(f"{minute // 60:02d}:{minute % 60:02d}")
        return "".join(values).encode("ascii")
    answer = bytearray()
    for i in range(0, len(page), 3):
        a, b, c = page[i:i + 3]
        if tag == "rgb":
            answer.append((a * 77 + b * 150 + c * 29 + 128) // 256)
        else:
            answer.append(c - a - b if c > a + b else 0)
    return bytes(answer)


def verify(payload):
    tag, pages = payload
    assert type(payload) is tuple and type(tag) is str and tag.isascii()
    assert type(pages) is tuple and all(type(p) is bytes for p in pages)
    assert len(repr(payload)) < 2**20
    expected = tuple(oracle(tag, p) for p in pages)
    assert len(repr(expected)) < 2**20
    replies = []
    for method in (trial.direct, trial.strong, trial.optimized):
        result = method(payload)
        assert type(result) is tuple and all(type(p) is bytes for p in result)
        assert result == expected
        replies.append(result)
    return replies, expected


def work(payload):
    tag, pages = payload
    width, stride, kernel = trial._operation(tag)
    step = width * 16
    chunks = [p[i:i + step] for p in pages for i in range(0, len(p), step)]
    # Even with all misses, none of the four generated jobs can evict a block.
    assert len(chunks) <= 256
    unique = set(chunks)
    repaired = []

    def observe(data):
        repaired.append(len(data) // width)
        return kernel(data)

    assert trial._patch(pages, width, stride, observe) == trial.direct(payload)
    return (sum(map(len, pages)) // width, sum(map(len, unique)) // width,
            sum(repaired), len(chunks), len(unique), len(repaired))


def extra(seed):
    draw = Random(seed).random
    for tag in ("rgb", "stock", "time"):
        width = 2 if tag == "time" else 3

        def page(n):
            if tag == "time":
                return b"".join(pack("<H", int(draw() * 1440)) for _ in range(n))
            return bytes(int(draw() * 256) for _ in range(n * width))

        yield tag, ()
        yield tag, (b"", b"", page(1), b"", page(1))
        for size in (1, 15, 16, 17, 32, 33):
            zero = bytes(size * width)
            examples = [zero, zero, page(size)]
            # Walk every record boundary, both low and high bytes.
            for i in range(len(zero)):
                for value in (1, 4 if tag == "time" and i % 2 else 128):
                    changed = zero[:i] + bytes([value]) + zero[i + 1:]
                    examples.extend((zero, changed, changed))
            examples.extend((page(size), page(size), zero, zero[:-width], zero))
            yield tag, tuple(examples)
        # Changing lengths with zero extensions, two distant edits and
        # snapshots either side of the integer conversion cutoff.
        n = 8192 // width
        p = page(n)
        yield tag, (p, p + bytes(width), p, page(1) + p[width:-width] + page(1),
                    p, p[:-width], p, bytes(n * width))
        # More distinct aligned blocks than the strong LRU retains.
        rows = tuple(page(16) for _ in range(270))
        yield tag, rows + rows[:4]


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    kept = []
    old = {}
    print("seed case direct_rows block_rows patch_rows probes misses patch_calls")
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert type(jobs) is dict and jobs == trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for name, job in jobs.items():
            assert job != old.get(name)
            kept.append(verify(job))
            print(seed, name, *work(job))
        for job in extra(seed):
            verify(job)
        assert jobs == trial.cases(seed)
        old = jobs
    assert all(all(reply == expected for reply in replies)
               for replies, expected in kept)
    print("OK")


if __name__ == "__main__":
    main()
