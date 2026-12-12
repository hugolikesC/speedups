"""Direct, scalar-level differential tests for splice.py."""

from itertools import product
from random import Random

if __package__:
    from .reuse import Edit
    from .splice import category_size, replace, update
    from .workloads import category_index, gallery, transform, workloads
else:
    from reuse import Edit
    from splice import category_size, replace, update
    from workloads import category_index, gallery, transform, workloads


def _drop_ascii(data: bytes) -> bytes:
    # A variable-width worker with entirely empty output for some spans.
    return bytes(b for b in data if b >= 128)


def _changed_text(before: str, after: str) -> bytes:
    """Independent oracle using Python scalar offsets, without byte comparisons."""
    lo = 0
    max_len = min(len(before), len(after))
    while lo < max_len and before[lo] == after[lo]:
        lo += 1
    count = 0
    while count < max_len - lo and before[-1 - count] == after[-1 - count]:
        count += 1
    return after[lo : len(after) - count].encode("utf-8")


def _snapshots() -> None:
    # Some distinct scalars share leading bytes, others share trailing bytes.
    alphabet = ("A", "\0", "é", "è", "Ω", "龙", "🧭", "\u0301")
    samples = ["", *alphabet, *map("".join, product(alphabet, repeat=2))]
    for before, after in product(samples, repeat=2):
        old, new = before.encode(), after.encode()
        calls = []

        def render(part):
            calls.append(part)
            return category_index(part)

        out = update(old, category_index(old), new, render, category_size)
        assert out == category_index(new)
        assert calls == ([] if old == new else [_changed_text(before, after)])
        assert update(old, _drop_ascii(old), new, _drop_ascii,
                      lambda b: len(_drop_ascii(b))) == _drop_ascii(new)


def _edits() -> None:
    rng = Random(824510)
    tokens = ("a", "&", "\r\n", "🧭", "é", "\u0301", "🧑‍🔬", "\0", "\U0010ffff")
    for _ in range(500):
        before = "".join(rng.choices(tokens, k=rng.randrange(50)))
        start = rng.randrange(len(before) + 1)
        stop = rng.randrange(start, len(before) + 1)
        inserted = "".join(rng.choices(tokens, k=rng.randrange(9)))
        old = before.encode()
        edit = Edit(len(before[:start].encode()), len(before[:stop].encode()),
                    inserted.encode())
        expected = (before[:start] + inserted + before[stop:]).encode()
        measures = []

        def size(part):
            measures.append(len(part))
            return category_size(part)

        result = replace(old, category_index(old), edit, category_index, size)
        assert result == (expected, category_index(expected))
        spans = [edit.start, edit.stop - edit.start, len(old) - edit.stop]
        assert sum(measures) <= len(old) - max(spans)
        for worker in (transform, _drop_ascii):
            def measure(part):
                return len(worker(part))
            result = replace(old, worker(old), edit, worker, measure)
            assert result == (expected, worker(expected))
            assert update(old, worker(old), expected, worker, measure) == result[1]


def _raises(error, fn, *args) -> None:
    try:
        fn(*args)
    except error:
        return
    raise AssertionError(f"expected {error.__name__} from {fn.__name__}")


def _invalid() -> None:
    old = "😃".encode()
    pair = old, category_index(old)
    task = category_index, category_size
    for i in (1, 2, 3):
        for lo, hi in ((0, i), (i, i), (i, 4)):
            _raises(ValueError, replace, *pair, Edit(lo, hi, b""), *task)
    for lo, hi in ((-1, 0), (0, 5), (4, 0)):
        _raises(ValueError, replace, *pair, Edit(lo, hi, b""), *task)
    for bad in (b"\xf0\x9f", b"\x80", b"\xed\xa0\x80", b"\xff" + old):
        _raises(UnicodeDecodeError, replace, *pair, Edit(0, 0, bad), *task)
        _raises(UnicodeDecodeError, update, *pair, bad, *task)
        _raises(UnicodeDecodeError, category_size, bad)
    _raises(TypeError, replace, *pair, Edit(False, 0, b""), *task)
    _raises(TypeError, replace, *pair, Edit(0, 0, "text"), *task)
    _raises(TypeError, update, *pair, "new", *task)
    _raises(TypeError, update, *pair, b"new", lambda b: "str", category_size)
    for wrong, error in ((None, TypeError), (-1, ValueError), (999, ValueError)):
        _raises(error, update, b"abc", b"abcdef", b"axc", category_index,
                lambda b: wrong)


def run() -> None:
    """Check composition, edit widths, oracle consumption and boundary errors."""
    if not __debug__:
        raise RuntimeError("Run the tests with Python assertions enabled")
    _snapshots()
    _edits()
    _invalid()
    for docs in [*workloads().values(), gallery(versions=3)]:
        result = category_index(docs[0])
        for old, new in zip(docs, docs[1:]):
            result = update(old, result, new, category_index, category_size)
            assert result == category_index(new)


if __name__ == "__main__":
    run()
    print("Known-edit and snapshot splice checks passed")
