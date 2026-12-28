"""Exact replacement windows on immutable bytes and Unicode strings."""
from __future__ import annotations

from pathlib import Path

from . import _native_build

__all__ = ("bounds", "peel", "build", "load")


def build(directory: str | Path) -> Path:
    """Compile the optional native version into a fresh directory."""
    return _native_build.build(directory, "_fastdiff", "diff.c")


def load(path: str | Path):
    """Load a trusted build and return a module exposing bounds and peel."""
    module = _native_build.load(path, "_fastdiff")
    if not all(callable(getattr(module, name, None)) for name in ("bounds", "peel")):
        raise ImportError("missing a required edit boundary function")
    return module


def _window(old, new, window):
    if type(old) is not type(new) or (type(old) is not str and type(old) is not bytes):
        raise TypeError("expected two plain bytes or two plain str objects")
    if not window:
        return 0, len(old), 0, len(new)
    if len(window) != 4 or any(type(i) is not int for i in window):
        raise TypeError("expected four plain integer offsets")
    a, b, p, q = window
    if not (0 <= a <= b <= len(old) and 0 <= p <= q <= len(new)):
        raise ValueError("invalid half-open window")
    return window


def _common(old, new, a, p, span, back):
    """Probe successively larger fragments, then subdivide the failing fragment."""
    done = 0
    width = 64
    test = new.endswith if back else new.startswith
    while done < span:
        k = min(width, span - done)
        if back:
            equal = test(old[a-k:a], 0, p)
        else:
            equal = test(old[a:a+k], p)
        if not equal:
            break
        done += k
        a += -k if back else k
        p += -k if back else k
        if width < 65536:
            width *= 4
    else:
        return done
    # At least one mismatch remains in k units. Drop a proved equal half or
    # keep a half containing a mismatch. Never inspect outside either window.
    while k > 1:
        half = k // 2
        if back:
            equal = test(old[a-half:a], 0, p)
        else:
            equal = test(old[a:a+half], p)
        if equal:
            done += half
            a += -half if back else half
            p += -half if back else half
            k -= half
        else:
            k = half
    return done


def bounds(old, new, /, *window):
    """Return two differing half-open intervals, favoring the longest prefix."""
    a, b, p, q = _window(old, new, window)
    m = min(b - a, q - p)
    if not m:
        return a, b, p, q
    if old is new and a == p:
        return a + m, b, p + m, q
    same_first = old[a] == new[p]
    if not same_first and old[b - 1] != new[q - 1]:
        return a, b, p, q
    if not window and same_first:
        # No copies, including the append and truncate cases.
        if len(old) <= len(new):
            if new.startswith(old):
                return m, b, m, q
        elif old.startswith(new):
            return m, b, m, q
    data = memoryview(old) if type(old) is bytes else old
    if same_first:
        head = _common(data, new, a, p, m, False)
        a += head
        p += head
        m -= head
    if m and b - a == q - p:
        m -= 1  # The already known mismatch also bounds the common suffix.
    if m and old[b - 1] == new[q - 1]:
        tail = _common(data, new, b, q, m, True)
        b -= tail
        q -= tail
    return a, b, p, q


def peel(old, new, /, *window):
    """Reproduce the word ranker's 32-unit power-of-two cuts, before seam repair."""
    a, b, p, q = _window(old, new, window)
    span = min(b - a, q - p)
    if span < 32:
        return a, b, p, q
    if type(old) is str:
        # Avoid copying a potentially enormous Unicode slice for each probe.
        span &= -32
        head = _common(old, new, a, p, span, False)
        if head == span:
            return a + span, b, p + span, q
        if b - a == q - p:
            limit = (b - a - head - 1) & -32
        else:
            limit = span & ((1 << (span ^ head).bit_length()) - 1)
        tail = _common(old, new, b, q, limit, True) & -32
        head &= -32
        if head + tail > span:
            left = right = 0
            for bit in reversed(range(5, span.bit_length())):
                step = 1 << bit
                if step <= min(span, head - left):
                    left += step
                    span -= step
                if step <= min(span, tail - right):
                    right += step
                    span -= step
            head, tail = left, right
        return a + head, b - tail, p + head, q - tail
    data = memoryview(old)
    step = 1 << (span.bit_length() - 1)
    while step >= 32:
        if step <= span and new.startswith(data[a:a+step], p):
            a += step
            p += step
            span -= step
        if step <= span and new.endswith(data[b-step:b], p, q):
            b -= step
            q -= step
            span -= step
        step //= 2
    return a, b, p, q
