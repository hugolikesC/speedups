"""Share a packed expansion across differently sized requests on one byte stream."""

from array import array
from dataclasses import dataclass


@dataclass
class Work:
    path: str
    keys: int = 0         # distinct request entries retained during the call
    dict_ops: int = 0     # key insert attempts, replacements and fetches
    planned: int = 0      # unique requests examined by the guard
    marked: int = 0       # multi-symbol ranges marked in the difference array
    swept: int = 0        # positions examined in a packing pass
    lookups: int = 0      # source bytes fetched and mapped through the codebook
    refs: int = 0         # fragment references put into sequences
    joins: int = 0
    terms: int = 0        # fragment references supplied to multi-part joins
    built: int = 0        # payload bytes assembled by joins
    sliced: int = 0       # payload bytes in proper nonempty bytes slices
    reads: int = 0        # packed index cells read
    writes: int = 0       # packed index cells written, including zero fill
    views: int = 0        # memoryview objects, including the parent


def _join(parts, w):
    if not parts:
        return b""
    if len(parts) == 1:
        return parts[0]
    out = b"".join(parts)
    w.joins += 1
    w.terms += len(parts)
    w.built += len(out)
    return out


def _span(src, table, a, b, w):
    if a == b:
        return b""
    if b == a + 1:
        w.lookups += 1
        return table[src[a]]
    pieces = [table[src[i]] for i in range(a, b)]
    w.lookups += len(pieces)
    w.refs += len(pieces)
    return _join(pieces, w)


def _pack(src, table, lo, hi, gaps, w):
    # Reuse each signed cell as a byte offset as soon as its delta is consumed.
    width = hi - lo
    index = array("i", [0]) * (width + 1)
    w.writes += width + 1
    if gaps is not None:
        for a, b in gaps:
            if b - a >= 2:
                index[a - lo] += 1
                index[b - lo] -= 1
                w.marked += 1
        w.reads += 2 * w.marked + width
        w.writes += 2 * w.marked

    depth = int(gaps is None)
    size = 0
    pieces = []
    for j in range(width):
        if gaps is not None:
            depth += index[j]
        index[j] = size
        if depth:
            part = table[src[lo + j]]
            pieces.append(part)
            size += len(part)
    index[width] = size
    w.swept += width
    w.writes += width + 1
    w.lookups += len(pieces)
    w.refs += len(pieces)
    return _join(pieces, w), index


def fanout(src, table, windows, *, method="auto", flat=False):
    """Return (ordered list of read-only views or bytes, work counters)."""
    if method not in ("direct", "memo", "primed", "whole", "packed", "auto"):
        raise ValueError("unknown method")
    w = Work(method)
    if method == "auto" and len(windows) < 2:
        w.path = "direct"

    # Eager full expansion needs no exact-key cache for view delivery.
    cache = None
    if w.path != "direct" and (method != "whole" or flat):
        cache = dict.fromkeys(windows)
        w.keys = len(cache)
        w.dict_ops = len(windows)

    lo, hi = 0, len(src)
    gaps = None
    if w.path in ("auto", "packed"):
        lo, hi = len(src), 0
        volume = 0
        connected = True
        for a, b in cache:
            if b - a >= 2:
                # An interval touching a connected prefix preserves connectivity.
                if volume and (a > hi or b < lo):
                    connected = False
                lo, hi = min(lo, a), max(hi, b)
                volume += b - a
        w.planned = len(cache)
        if not volume:
            lo = hi = 0
        width = hi - lo
        if method == "auto" and volume < 2 * width + 8 * len(cache):
            w.path = "direct" if len(cache) == len(windows) else "memo"
        elif connected:
            w.path = "dense"
        else:
            w.path = "union"
            gaps = cache

    if w.path == "direct":
        if flat:
            return [_span(src, table, a, b, w) for a, b in windows], w
        w.views = len(windows)
        return [memoryview(_span(src, table, a, b, w)) for a, b in windows], w
    if w.path in ("memo", "primed"):
        if w.path == "primed":
            fragments = tuple(map(table.__getitem__, src))
            w.lookups = w.refs = len(src)
            for key in cache:
                a, b = key
                parts = fragments[a:b]
                if parts is not fragments:
                    w.refs += len(parts)
                cache[key] = _join(parts, w)
        else:
            for key in cache:
                cache[key] = _span(src, table, *key, w)
    elif w.path in ("whole", "dense", "union"):
        payload, index = _pack(src, table, lo, hi, gaps, w)
        if not flat:
            root = memoryview(payload)
            w.views = 1 + len(windows)
            replies = []
            for a, b in windows:
                if a == b:
                    replies.append(memoryview(b""))
                elif b == a + 1 and w.path != "whole":
                    replies.append(memoryview(table[src[a]]))
                    w.lookups += 1
                else:
                    replies.append(root[index[a-lo]:index[b-lo]])
                    w.reads += 2
            return replies, w
        for key in cache:
            a, b = key
            if a == b:
                cache[key] = b""
            elif b == a + 1 and w.path != "whole":
                cache[key] = table[src[a]]
                w.lookups += 1
            else:
                left, right = index[a-lo], index[b-lo]
                w.reads += 2
                if left == 0 and right == len(payload):
                    cache[key] = payload
                else:
                    cache[key] = payload[left:right]
                    w.sliced += right - left

    w.dict_ops += len(cache) + len(windows)
    if flat:
        return [cache[q] for q in windows], w
    w.views = len(windows)
    return [memoryview(cache[q]) for q in windows], w


def samples():
    rgb = tuple(bytes((i, i // 2, 255 - i)) for i in range(256))
    row = bytes(range(256))
    crops = [(i, 96 + 2 * i) for i in range(64)]
    yield "pixels", row, rgb, crops * 3

    events = (b"open\n", b"ready\n", b"", b"save\n", b"close\n", b"warn\n") * 42
    events += (b"", b"", b"", b"details " + b"." * 4087 + b"\n")
    log = bytes(i % 6 if i < 96 or i >= 160 else 255 for i in range(256))
    panels = [(s + i, s + 48 + 2 * i) for s in (0, 160) for i in range(24)]
    yield "events", log, events, panels * 4

    escape = [bytes([i]) for i in range(256)]
    escape[38], escape[60], escape[62] = b"&amp;", b"&lt;", b"&gt;"
    text = b"A & B < C > D.  " * 16
    yield "markup", text, tuple(escape), [(0, 8 + 3 * i) for i in range(80)]

    yield "repeat", row, rgb, [(50, 170)] * 128
    yield "single", row, rgb, [(i, i + 1) for i in range(256)]
    yield "sparse", row, rgb, [(i, i + 4) for i in range(0, 256, 16)]
    # The only long fragment is already directly usable by a singleton.
    mostly_empty = (b"",) * 255 + (b"." * 4096,)
    yield "skew", bytes(127) + b"\xff", mostly_empty, (
        [(0, k) for k in range(32, 96)] + [(127, 128)])
    islands = [(s, s + k) for s in (0, 4000) for k in range(16, 80)]
    yield "islands", row * 16, rgb, islands


def demo():
    print("case mode strategy path R D delivered keys dict plan marks sweep "
          "lookup refs joins terms built sliced indexR indexW views")
    for name, src, table, requests in samples():
        expected = [b"".join(table[x] for x in src[a:b]) for a, b in requests]
        for flat in (False, True):
            for method in ("direct", "memo", "primed", "whole", "packed", "auto"):
                got, w = fanout(src, table, requests, method=method, flat=flat)
                assert got == expected
                if flat:
                    assert all(type(x) is bytes for x in got)
                else:
                    assert all(type(x) is memoryview and x.readonly for x in got)
                print(name, "bytes" if flat else "view", method, w.path,
                      len(requests), len(set(requests)), sum(map(len, got)),
                      w.keys, w.dict_ops, w.planned, w.marked, w.swept, w.lookups,
                      w.refs, w.joins, w.terms, w.built, w.sliced, w.reads,
                      w.writes, w.views)


if __name__ == "__main__":
    demo()
