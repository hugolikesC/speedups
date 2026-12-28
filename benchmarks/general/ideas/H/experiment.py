"""Compact packed rows under one shared binary mask, preserving byte order."""

from itertools import compress


_MIN_SPAN = 256


def _shape(flags, buffers):
    if type(flags) is not bytes or not buffers:
        raise TypeError("expected a bytes mask and at least one packed buffer")
    n = len(flags)
    widths = []
    for data in buffers:
        if type(data) is not bytes:
            raise TypeError("expected immutable bytes")
        if (n and (not data or len(data) % n)) or (not n and data):
            raise ValueError("each buffer must contain one fixed-width field per row")
        widths.append(len(data) // n if n else 0)
    kept = flags.count(1)
    if kept != n and kept + flags.count(0) != n:
        raise ValueError("only binary flags are valid")
    return n, kept, widths


def _spans(flags, kept, bounded, audit):
    # Validation gave the exact number of ones. Never search past the last
    # possible selected byte when looking for the end of a run.
    spans = []
    budget = max(1, kept // 8)
    pos, remaining = 0, kept
    while remaining:
        a = flags.find(1, pos)
        b = flags.find(0, a + 1, a + remaining)
        if b < 0:
            pos = a + remaining
            spans.append((a, pos))
            remaining = 0
            break
        spans.append((a, b))
        remaining -= b - a
        pos = b + 1
        if bounded:
            if len(spans) == budget:
                break
            if len(spans) == 8 and kept - remaining < 64:
                # A short prefix can mislead. The remaining gaps bound the
                # run count. If inconclusive, count starts in the suffix in C.
                possible = min(remaining, len(flags) - pos - remaining + 1)
                if 8 + possible > budget:
                    if audit is not None:
                        audit["gate"] = len(flags) - pos + 1
                    if 8 + flags.count(b"\x00\x01", pos - 1) > budget:
                        break
    if audit is not None:
        audit["search"] = pos
        audit["planned"] = len(spans)
    return spans if remaining == 0 else None


def _column(data, width, flags, spans, mode, audit):
    if spans is None or mode == "rows":
        if audit is not None:
            audit["filter"] += len(flags)
        if width == 1:
            if audit is not None:
                audit["read"] += len(data)
            return bytes(compress(data, flags))
        offsets = compress(range(0, len(data), width), flags)
        source = memoryview(data) if mode == "views" else data
        pieces = [source[i:i + width] for i in offsets]
    elif mode == "slices":
        pieces = [data[a * width:b * width] for a, b in spans]
    else:
        view = memoryview(data)
        pieces = [view[a * width:b * width] for a, b in spans]
    result = b"".join(pieces)
    if audit is not None:
        if mode == "views":
            audit["views"] += 1 + len(pieces)
            audit["read"] += sum(v.nbytes for v in pieces)
        else:
            count = sum(map(len, pieces))
            audit["slices"] += len(pieces)
            audit["temporary"] += count
            audit["read"] += 2 * count  # source to slices, then slices to output
    return result


def _run(flags, buffers, policy, audit=None):
    n, kept, widths = _shape(flags, buffers)
    if audit is not None:
        audit.update(rows=n, kept=kept, checked=n if kept == n else 2 * n,
                     search=0, gate=0, filter=0, planned=0, views=0, slices=0,
                     temporary=0, read=0, returned=kept * sum(widths), written=0, mode="reuse")
    if kept == n:
        return buffers
    if not kept:
        return (b"",) * len(buffers)

    if kept == 1:
        first = flags.find(1)
        spans = [(first, first + 1)]
        if audit is not None:
            audit.update(search=first + 1, planned=1)
    elif policy in ("rows", "borrow"):
        spans = None
    else:
        spans = _spans(flags, kept, policy == "auto", audit)

    if spans and len(spans) == 1:
        a, b = spans[0]
        answer = tuple(data[a * w:b * w] for data, w in zip(buffers, widths))
        if audit is not None:
            count = sum(map(len, answer))
            audit.update(mode="single", read=count, written=count)
        return answer

    out = []
    for data, width in zip(buffers, widths):
        if spans is None:
            borrow = policy == "borrow" and width > 1
            use_views = borrow or (policy == "auto" and width >= _MIN_SPAN)
            mode = "views" if use_views else "rows"
        elif policy == "slices":
            mode = "slices"
        elif kept * width >= _MIN_SPAN * len(spans):
            mode = "views"
        else:
            mode = "rows" if width == 1 else "slices"
        out.append(_column(data, width, flags, spans, mode, audit))
        if audit is not None:
            audit["mode"] = mode if len(out) == 1 else audit["mode"] + "/" + mode
            audit["written"] += len(out[-1])
    return tuple(out)


def select(flags, *buffers):
    """Return one packed bytes object per input, retaining rows flagged with 1."""
    return _run(flags, buffers, "auto")


def direct(flags, *buffers):
    """Reference using one slice per selected field."""
    return _run(flags, buffers, "rows")


def borrowed_rows(flags, *buffers):
    """Use a separate memoryview for each selected multibyte field."""
    return _run(flags, buffers, "borrow")


def sliced_runs(flags, *buffers):
    """Coalesce runs, then join ordinary bytes slices."""
    return _run(flags, buffers, "slices")


def _examples():
    # Two signed 16-bit channels per frame of a synthetic sensor recording.
    from struct import pack
    n = 16384
    samples = b"".join(pack("<hh", (i * 29) % 30000, -(i * 41 % 30000)) for i in range(n))
    flags = bytearray(n)
    for a, b in ((640, 2688), (4096, 7168), (8192, 10240), (13200, 15248)):
        flags[a:b] = b"\x01" * (b - a)
    yield "recording", bytes(flags), (samples,)

    # Extract the marked pixels in raster order from a 320 by 96 RGB image.
    rgb = bytes((i * 17 + i // 960) % 256 for i in range(320 * 96 * 3))
    mask = (bytes(48) + b"\x01" * 224 + bytes(48)) * 96
    yield "raster", mask, (rgb,)

    # One inventory selection applied to three independently packed columns.
    n = 8192
    codes = b"".join(f"BX{i:06d}".encode("ascii") for i in range(n))
    stock = b"".join(pack("<I", (i * 47) % 1000) for i in range(n))
    bins = b"".join(f"AISLE{i // 64:07d}".encode("ascii") for i in range(n))
    keep = (bytes(96) + b"\x01" * 512 + bytes(416)) * 8
    yield "inventory", keep, (codes, stock, bins)

    yield "alternating", b"\x01\x00" * (n // 2), (stock,)
    yield "one_run", bytes(2048) + b"\x01" * 4096 + bytes(2048), (codes,)
    yield "tiny", b"\x00\x01\x00\x01\x00\x00", (stock[:24],)

    # A fragmented prefix followed by a dense tail. The gap bound matters.
    yield "late_cluster", b"\x01\x00" * 8 + b"\x01" * (n - 16), (codes,)
    yield "short_runs", (b"\x01" * 7 + b"\x00") * (n // 8), (codes,)


def demonstrate():
    keys = ("rows", "kept", "checked", "search", "gate", "filter", "planned", "slices",
            "views", "temporary", "read", "returned", "written")
    print("case policy mode", *keys)
    for name, flags, columns in _examples():
        expected = direct(flags, *columns)
        for policy in ("rows", "borrow", "slices", "auto"):
            stats = {}
            actual = _run(flags, columns, policy, stats)
            if actual != expected or any(type(v) is not bytes for v in actual):
                raise AssertionError(name)
            print(name, policy, stats["mode"], *(stats[k] for k in keys))


if __name__ == "__main__":
    demonstrate()
