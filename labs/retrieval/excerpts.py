"""Pack ranked local search results as UTF-8 JSON lines for command-line tools."""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass


Cost = int | float
Measure = Callable[[str], Cost]
_FULL = b',"truncated":false}'
_CUT = b',"truncated":true}'
_MIN_RECORD = len(b'{"id":0,"text":"a"' + _CUT)


@dataclass(frozen=True, slots=True)
class PreparedExcerpts:
    """Packed records with zero-based source IDs in display order.

    byte_count is the exact UTF-8 size of text. cost is the optional measurement
    of the entire text. truncated_doc_id identifies a partial final record.
    Both optional fields use None when absent.
    """

    text: str
    doc_ids: tuple[int, ...]
    byte_count: int
    cost: Cost | None
    truncated_doc_id: int | None


def _number(value: Cost, name: str) -> Cost:
    if type(value) not in (int, float):
        raise TypeError(f"{name} must be an int or float")
    if type(value) is float and not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


def _measure(cost: Measure, text: str) -> Cost:
    value = _number(cost(text), "cost result")
    if value < 0:
        raise ValueError("cost result must be nonnegative")
    return value


def _quote(text: str) -> bytes:
    # Escape all extra separators recognized by Python's str.splitlines().
    return (
        json.dumps(text, ensure_ascii=False)
        .replace("\x85", "\\u0085")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
        .encode("utf-8")
    )


def _fit_bytes(tag: bytes, source: str, available: int) -> tuple[bytes, int] | None:
    """Find the longest nonempty prefix that fits, including all framing."""
    space = available - len(tag)
    if len(source) + 2 + len(_FULL) <= space:
        value = _quote(source)
        if len(value) + len(_FULL) <= space:
            return tag + value + _FULL, len(source)

    # Each code point costs at least one byte. Search only the budgeted prefix,
    # even if the file contains a single enormous line. Escaping is additive
    # after subtracting the two quotes. Each probe encodes half the unresolved
    # interval, so the total number of characters examined is linear.
    remaining = space - len(_CUT) - 2
    lo, hi = 0, min(len(source) - 1, remaining)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        used = len(_quote(source[lo:mid])) - 2
        if used <= remaining:
            lo = mid
            remaining -= used
        else:
            hi = mid - 1
    if not lo:
        return None
    return tag + _quote(source[:lo]) + _CUT, lo


def _fit_cost(
    output: bytearray,
    tag: bytes,
    source: str,
    row: bytes,
    take: int,
    cost: Measure,
    limit: Cost,
) -> tuple[bytes, int, Cost] | None:
    """Check complete output each time so costs may span record boundaries."""
    measured = _measure(cost, (output + row).decode("utf-8"))
    if measured <= limit:
        return row, take, measured
    best = None
    lo, hi = 1, take - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        candidate = tag + _quote(source[:mid]) + _CUT
        measured = _measure(cost, (output + candidate).decode("utf-8"))
        if measured <= limit:
            best = candidate, mid, measured
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def prepare_excerpts(
    documents: Sequence[str],
    hits: Iterable[tuple[int, float]],
    max_bytes: int,
    *,
    cost: Measure | None = None,
    max_cost: Cost | None = None,
) -> PreparedExcerpts:
    """Pack positive search hits in the supplied rank order.

    A hit contains a zero-based document index and a finite score. Empty
    documents and repeated positive hits are skipped. Supply Unicode text
    encodable as UTF-8. Each output line is a JSON object with id, text and
    truncated fields. LF separates lines and there is no trailing newline.
    The byte cap covers all escaping, fields and separators.

    Prefer each complete document, then its longest fitting proper prefix in
    Unicode code points. Skip a document if no nonempty part fits. Stop after
    the first partial document. A cut may split a multi-code-point grapheme.

    A deterministic cost function may return a finite nonnegative int or float.
    Without max_cost it is called once on the final string. With max_cost the
    empty string must fit and each candidate is measured as a whole. Prefix
    search is exact when this measurement is nondecreasing with prefix length
    for truncated records. Other measurements still obey both caps but can
    leave space unused. Callback errors propagate.
    """
    if type(max_bytes) is not int:
        raise TypeError("max_bytes must be an integer")
    if max_bytes < 0:
        raise ValueError("max_bytes must be nonnegative")
    if isinstance(documents, (str, bytes)):
        raise TypeError("documents must be a sequence of strings")
    measured = None
    if max_cost is not None:
        if cost is None:
            raise ValueError("max_cost requires a cost function")
        if _number(max_cost, "max_cost") < 0:
            raise ValueError("max_cost must be nonnegative")
        measured = _measure(cost, "")
        if measured > max_cost:
            raise ValueError("the empty string exceeds max_cost")

    output = bytearray()
    selected: dict[int, None] = {}
    partial = None
    if max_bytes < _MIN_RECORD:
        hits = ()
    for doc_id, score in hits:
        if _number(score, "score") <= 0:
            continue
        if type(doc_id) is not int:
            raise TypeError("document ID must be an integer")
        if not 0 <= doc_id < len(documents):
            raise IndexError(f"document ID {doc_id} is outside the corpus")
        if doc_id in selected:
            continue
        source = documents[doc_id]
        if not isinstance(source, str):
            raise TypeError("document must be a string")
        if not source:
            continue
        tag = (b"\n" if output else b"") + b'{"id":%d,"text":' % doc_id
        fit = _fit_bytes(tag, source, max_bytes - len(output))
        if fit is None:
            continue
        row, take = fit
        if max_cost is not None and cost is not None:
            capped = _fit_cost(output, tag, source, row, take, cost, max_cost)
            if capped is None:
                continue
            row, take, measured = capped
        output.extend(row)
        selected[doc_id] = None
        if take < len(source):
            partial = doc_id
            break
        if max_bytes - len(output) <= _MIN_RECORD:
            break  # A further record would also need its leading LF.

    text = output.decode("utf-8")
    if cost is not None and max_cost is None:
        measured = _measure(cost, text)
    return PreparedExcerpts(text, tuple(selected), len(output), measured, partial)
