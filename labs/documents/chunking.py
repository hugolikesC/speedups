"""Deterministic, lossless UTF-8 byte chunks for the document benchmark.

All sizes count bytes. The splitters preserve text, including Unicode forms and
original delimiters. Each chunk is independently valid UTF-8. A malformed input
raises UnicodeDecodeError during iteration, possibly after a valid prefix.
Chunks respect Unicode scalar boundaries. A cluster of several scalars, such
as a base character and a combining mark, may span chunks.

Gear and CRC select boundaries only. Neither establishes content equality.
Compare the original bytes when verifying a reused chunk.
"""
from binascii import crc32
from collections.abc import Iterator
from hashlib import sha256


# Fixed byte order and an explicitly versioned table keep boundaries independent
# of Python's hash seed, CPU architecture and any global random-number state.
_SPACE = 1 << 64
_MASK = _SPACE - 1
_GEAR = tuple(
    int.from_bytes(sha256(b"utf8-gear-v1" + bytes([b])).digest()[:8], "big")
    for b in range(256)
)


def _check(data: bytes, maximum: int) -> None:
    if not isinstance(data, bytes):
        raise TypeError("data must be bytes")
    if type(maximum) is not int:
        raise TypeError("maximum must be an integer byte count")
    if maximum < 4:
        raise ValueError("maximum must allow a four-byte UTF-8 scalar")


def _check_range(data: bytes, minimum: int, target: int, maximum: int) -> None:
    _check(data, maximum)
    if type(minimum) is not int or type(target) is not int:
        raise TypeError("minimum and target must be integer byte counts")
    if not 1 <= minimum <= target <= maximum:
        raise ValueError("require 1 <= minimum <= target <= maximum")


def _fit(data: bytes, end: int) -> int:
    """Back up a hard limit by at most three continuation bytes."""
    if end < len(data):
        floor = end - 3
        while end > floor and data[end] & 0xC0 == 0x80:
            end -= 1
    return end


def _verified(data: bytes, start: int, end: int) -> bytes:
    chunk = data[start:end]
    if not chunk.isascii():
        chunk.decode("utf-8", "strict")
    return chunk


def split_fixed(data: bytes, maximum: int) -> Iterator[bytes]:
    """Yield the longest whole-scalar prefix fitting each byte budget."""
    _check(data, maximum)
    n = len(data)
    start = 0
    while start < n:
        end = _fit(data, min(n, start + maximum))
        yield _verified(data, start, end)
        start = end


def _scalar_end(data: bytes, end: int, limit: int) -> int:
    """Complete a selected scalar when it fits, backing up otherwise."""
    while end < limit and data[end] & 0xC0 == 0x80:
        end += 1
    return _fit(data, end) if end == limit else end


def _gear_cut(data: bytes, start: int, first: int, pivot: int, limit: int,
              early: int, late: int) -> int:
    # In h <- (2*h + gear[byte]) mod 2^64, every contribution more than
    # 64 bytes old vanishes. Warm up the final 63 before the first test.
    gear, mask = _GEAR, _MASK
    h = 0
    for byte in data[max(start, first - 64):first - 1]:
        h = (h + h + gear[byte]) & mask
    # Split the loop so each candidate has one threshold comparison.
    for i in range(first - 1, pivot):
        h = (h + h + gear[data[i]]) & mask
        if h < early:
            return i + 1
    for i in range(pivot, limit):
        h = (h + h + gear[data[i]]) & mask
        if h < late:
            return i + 1
    return limit


def split_cdc(data: bytes, minimum: int, target: int, maximum: int) -> Iterator[bytes]:
    """Yield Gear-selected chunks with a hard maximum of at least four bytes.

    Require 1 <= minimum <= target <= maximum. A last chunk may be shorter
    than minimum. Otherwise a hard cut can miss minimum by up to three bytes
    to avoid splitting a scalar. Target tunes the probability of a cut.
    The mean depends on the input text.
    """
    _check_range(data, minimum, target, maximum)
    if minimum == maximum:
        yield from split_fixed(data, maximum)
        return

    # A smaller acceptance range before target discourages short chunks.
    # Increase the range after target to reduce forced cuts at maximum.
    span = target - minimum + 1
    early = _SPACE // (2 * span)
    late = min(_SPACE, 3 * _SPACE // span)
    n = len(data)
    start = 0
    while start < n:
        limit = min(start + maximum, n)
        if limit - start <= minimum:
            end = _fit(data, limit)
        else:
            end = _gear_cut(data, start, start + minimum, min(start + target - 1, limit),
                            limit, early, late)
            end = _scalar_end(data, end, limit)
        yield _verified(data, start, end)
        start = end


# Three distinct low-bit classes give a non-overlapping motif, with probability
# 1/64 at a position under independent, uniformly distributed bytes.
_CLASSES = bytes(b & 3 for b in range(256))
_MOTIF = bytes((2, 0, 3))
_PAGE = 128 * 1024


def split_anchor(data: bytes, minimum: int, target: int, maximum: int) -> Iterator[bytes]:
    """Find sparse candidates in native byte operations and screen by CRC32.

    The same size and UTF-8 guarantees as split_cdc apply. Only windows ending
    in the fixed low-bit motif are eligible. The CRC covers up to 64 original
    bytes ending there, even across a chunk boundary. Auxiliary search memory
    is bounded independently of document length. Equal input yields
    equal cuts, with no dependence on earlier revisions.

    Candidate density varies by input. A document with no motif degenerates
    to fixed chunks, and repetitive candidates can all be accepted or all
    missed. Very small requested sizes may also force frequent maximum cuts.
    """
    _check_range(data, minimum, target, maximum)
    if minimum == maximum:
        yield from split_fixed(data, maximum)
        return

    n = len(data)
    if n <= minimum:
        if n:
            yield _verified(data, 0, n)
        return

    span = target - minimum + 1
    # Compensate for the 1/64 nominal candidate density. Thresholds >= 2^32
    # accept every candidate.
    early = (32 << 32) // span
    late = (192 << 32) // span
    start = base = 0
    if n <= _PAGE:
        page = data.translate(_CLASSES)
    else:
        page = b""
    page_end = len(page)
    full = ()
    while start < n:
        # A match against a previously validated full-size block also
        # establishes its exact length. Keep the three phases of a possible
        # repeated three-byte motif within one page of extra memory.
        if full and data.startswith(full, start):
            yield data[start:start + maximum]
            start += maximum
            continue

        limit = min(start + maximum, n)
        pivot = start + target
        cut = limit
        pos = max(0, start + minimum - 3)
        while pos + 3 <= limit:
            if pos < base or pos + 3 > page_end:
                base = pos
                page_end = min(n, base + _PAGE + 2)
                page = data[base:page_end].translate(_CLASSES)
            # Search this page entirely in page-relative coordinates.
            stop = limit - base
            offset = pos - base
            while (hit := page.find(_MOTIF, offset, stop)) >= 0:
                # The motif cannot overlap itself.
                offset = hit + 3
                pos = base + offset
                threshold = early if pos < pivot else late
                if crc32(data[pos - 64 if pos >= 64 else 0:pos]) < threshold:
                    cut = pos
                    break
            if cut < limit or limit <= page_end:
                break
            # Include the last two bytes in the next page so a motif
            # crossing this seam is searched exactly once.
            pos = page_end - 2

        end = _scalar_end(data, cut, limit)
        piece = _verified(data, start, end)
        yield piece
        if minimum >= 64 and end >= cut:
            # Every candidate's CRC window lies inside this piece. If the
            # hard cap forced a scalar retreat (end < cut), unseen bytes
            # could have influenced the cut, so skip both shortcuts.
            if len(piece) == maximum and 3 * maximum <= _PAGE:
                full = (piece,) + full[:2]
            while data.startswith(piece, end):
                yield piece
                end += len(piece)
        start = end
