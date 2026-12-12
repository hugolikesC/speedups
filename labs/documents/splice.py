"""Exact single-range updates for UTF-8 transforms with measurable output.

The caller supplies a valid old UTF-8 document and its correct output under
the same deterministic worker. For every scalar-safe concatenation x + y,
worker(x + y) must equal worker(x) + worker(y), and measure(x) must equal
len(worker(x)). No normalization is performed. The old result is trusted
so unchanged text need not be reprocessed to check those assumptions.

Use replace() with a known byte edit or update() with a new full snapshot.
An output-size oracle can make either faster than content-based chunking.
Several distant edits may instead force update() to redo a large interval.
"""

from collections.abc import Callable

if __package__:
    from .reuse import Edit
else:
    from reuse import Edit


Worker = Callable[[bytes], bytes]
Measure = Callable[[bytes], int]


def category_size(part: bytes) -> int:
    """Output size of workloads.category_index, two bytes per Unicode scalar."""
    if type(part) is not bytes:
        raise TypeError("expected UTF-8 bytes")
    return 2 * (len(part) if part.isascii() else len(part.decode("utf-8")))


def _size(part: bytes, measure: Measure) -> int:
    if not part:
        return 0
    value = measure(part)
    if type(value) is not int:
        raise TypeError("measure must return an integer byte count")
    if value < 0:
        raise ValueError("negative output byte count")
    return value


def _splice(
    old: bytes, output: bytes, start: int, stop: int, inserted: bytes,
    worker: Worker, measure: Measure,
) -> bytes:
    # The lengths of the three output pieces sum to the known total. Measure
    # the two shortest input spans and infer the third, even for a large cut.
    if not inserted.isascii():
        inserted.decode("utf-8")
    head, middle, tail = start, stop - start, len(old) - stop
    if middle >= max(head, tail):
        left = _size(old[:start], measure)
        right = len(output) - _size(old[stop:], measure)
    elif head >= tail:
        right = len(output) - _size(old[stop:], measure)
        left = right - _size(old[start:stop], measure)
    else:
        left = _size(old[:start], measure)
        right = left + _size(old[start:stop], measure)
    if not 0 <= left <= right <= len(output):
        raise ValueError("output length inconsistent with measure")
    changed = worker(inserted)
    if type(changed) is not bytes:
        raise TypeError("worker must return bytes")
    if left == 0 and right == len(output):
        return changed
    view = memoryview(output)
    return b"".join((view[:left], changed, view[right:]))


def replace(
    old_data: bytes, old_value: bytes, edit: Edit, worker: Worker, measure: Measure,
) -> tuple[bytes, bytes]:
    """Return (new input, new output) after one supplied UTF-8 byte edit.

    Offsets are relative to old_data, with an exclusive stop. Both endpoints
    must be scalar boundaries. See the module contract for worker and measure.
    """
    if type(old_data) is not bytes or type(old_value) is not bytes:
        raise TypeError("expected old input and output bytes")
    if not isinstance(edit, Edit) or type(edit.replacement) is not bytes:
        raise TypeError("expected an Edit with a bytes replacement")
    start, stop, inserted = edit.start, edit.stop, edit.replacement
    if type(start) is not int or type(stop) is not int:
        raise TypeError("expected integer byte offsets")
    if not 0 <= start <= stop <= len(old_data):
        raise ValueError("invalid edit interval")
    for pos in (start, stop):
        if pos < len(old_data) and old_data[pos] & 0xC0 == 0x80:
            raise ValueError("edit splits a UTF-8 scalar")
    if stop - start == len(inserted) and old_data.startswith(inserted, start):
        return old_data, old_value
    value = _splice(old_data, old_value, start, stop, inserted, worker, measure)
    view = memoryview(old_data)
    return b"".join((view[:start], inserted, view[stop:])), value


def _difference(old: bytes, new: bytes) -> tuple[int, int, bytes]:
    """Find the smallest scalar-safe replacement after a maximal shared prefix."""
    # Only compare the as-yet unverified part of each trial prefix/suffix.
    # The lengths of the probed ranges decrease geometrically. Bytes are
    # compared in native code without materializing either unchanged side.
    view = memoryview(old)
    bound = min(len(old), len(new))
    low, high = 0, bound
    while low < high:
        mid = (low + high + 1) // 2
        if new.startswith(view[low:mid], low):
            low = mid
        else:
            high = mid - 1
    start = low
    while start and start < len(old) and old[start] & 0xC0 == 0x80:
        start -= 1

    low, high = 0, bound - start
    while low < high:
        mid = (low + high + 1) // 2
        if new.startswith(view[len(old) - mid : len(old) - low], len(new) - mid):
            low = mid
        else:
            high = mid - 1
    while low and old[-low] & 0xC0 == 0x80:
        low -= 1
    return start, len(old) - low, new[start : len(new) - low]


def update(
    old_data: bytes, old_value: bytes, new_data: bytes,
    worker: Worker, measure: Measure,
) -> bytes:
    """Transform a snapshot by reusing unchanged scalar-safe prefix and suffix.

    No edit offsets are assumed. If multiple changes occur, the worker sees
    the entire intervening interval. See the module contract for assumptions.
    """
    if any(type(x) is not bytes for x in (old_data, old_value, new_data)):
        raise TypeError("expected byte inputs and output")
    if old_data == new_data:
        return old_value
    start, stop, inserted = _difference(old_data, new_data)
    return _splice(old_data, old_value, start, stop, inserted, worker, measure)
