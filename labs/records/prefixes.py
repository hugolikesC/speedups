"""Reusable compact JSON records and exact, scope-aware prefix ordering.

The wire format is a JSON object with fixed fields followed by an array of
records. RecordPrefix snapshots the fields and initial records once. A build
only encodes the changing records. No item, key or character is reordered.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import chain
import json
from typing import Iterable, Sequence, TypeVar


_ENCODE = json.JSONEncoder(
    ensure_ascii=False, allow_nan=False, separators=(",", ":")
).encode
_T = TypeVar("_T")


def _validate(value, visiting: set[int]) -> None:
    """Reject values that the standard encoder would silently coerce."""
    kind = type(value)
    if kind is str or kind is int or kind is bool or value is None or kind is float:
        return
    if kind is not dict and kind is not list:
        raise TypeError("use JSON values with builtin list and dict containers")
    ident = id(value)
    if ident in visiting:
        raise ValueError("circular JSON input")
    visiting.add(ident)
    if kind is dict:
        for key, child in value.items():
            if type(key) is not str:
                raise TypeError("all object keys must be strings")
            _validate(child, visiting)
    else:
        for child in value:
            _validate(child, visiting)
    visiting.remove(ident)


def _compact(value) -> bytes:
    try:
        _validate(value, set())
        return _ENCODE(value).encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("a string contains a surrogate code point") from exc
    except RecursionError as exc:
        raise ValueError("nested JSON exceeds the interpreter recursion limit") from exc


def _check_records(records: list[dict]) -> None:
    if type(records) is not list:
        raise TypeError("records must be a list")
    for record in records:
        if type(record) is not dict:
            raise TypeError("each record must be an object")
        if not record:
            raise ValueError("a record must have at least one field")


def _items(records: list[dict]) -> tuple[bytes, ...]:
    _check_records(records)
    return tuple(_compact(record) for record in records)


@dataclass(frozen=True, slots=True, init=False, eq=False, repr=False)
class RecordPrefix:
    """Compile the leading records and fixed metadata of a JSON object.

    The serialized header and the caller's scope determine which documents
    can be grouped. Scope is local and does not appear in the JSON.
    """

    _key: tuple[str, bytes]
    _base: bytes
    _prefix: tuple[bytes, ...]

    def __init__(
        self,
        prefix_records: list[dict],
        *,
        scope: str = "",
        fields: dict | None = None,
        array_key: str = "records",
    ):
        if type(scope) is not str or type(array_key) is not str:
            raise TypeError("scope and array_key must be strings")
        if not array_key:
            raise ValueError("array_key must be nonempty")
        scope.encode("utf-8")
        if fields is None:
            fields = {}
        if type(fields) is not dict:
            raise TypeError("fields must be an object")
        if array_key in fields:
            raise ValueError("fields already contains the array key")
        header = _compact(fields)[:-1] + (b"," if fields else b"")
        header += _compact(array_key) + b":["
        items = _items(prefix_records)
        object.__setattr__(self, "_key", (scope, header))
        object.__setattr__(self, "_prefix", items)
        object.__setattr__(self, "_base", header + b",".join(items))

    @property
    def prefix_bytes(self) -> int:
        """Length of the fixed header and all leading records in UTF-8."""
        return len(self._base)

    def build(self, suffix_records: list[dict]) -> Prepared:
        """Snapshot a document with at least one record in the combined array."""
        additional = _items(suffix_records)
        if not additional and not self._prefix:
            raise ValueError("a document needs at least one record")
        tail = b",".join(additional)
        if self._prefix and additional:
            tail = b"," + tail
        return Prepared(self, additional, tail + b"]}")

    def render(self, suffix_records: list[dict]) -> bytes:
        """Emit one contiguous document when no planning metadata is needed."""
        _check_records(suffix_records)
        if not suffix_records:
            if not self._prefix:
                raise ValueError("a document needs at least one record")
            return self._base + b"]}"
        if len(suffix_records) == 1:
            tail = _compact(suffix_records[0])
        else:
            tail = _compact(suffix_records)[1:-1]
        return b"".join((self._base, b"," if self._prefix else b"", tail, b"]}"))


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class Prepared:
    """A snapshot produced by RecordPrefix.build. All stored parts are immutable."""

    _layout: RecordPrefix
    _suffix: tuple[bytes, ...]
    _tail: bytes

    @property
    def items(self) -> tuple[bytes, ...]:
        """All encoded records. The combined tuple is assembled on demand."""
        return self._layout._prefix + self._suffix

    @property
    def item_count(self) -> int:
        return len(self._layout._prefix) + len(self._suffix)

    @property
    def scope(self) -> str:
        return self._layout._key[0]

    def __len__(self) -> int:
        """The length in bytes, without allocating the contiguous document."""
        return self._layout.prefix_bytes + len(self._tail)

    def chunks(self) -> tuple[bytes, bytes]:
        """Two immutable chunks suitable for an ordered pair of writes."""
        return self._layout._base, self._tail

    def body(self) -> bytes:
        """Materialize a single compact UTF-8 JSON document."""
        return self._layout._base + self._tail

    def payload(self) -> dict:
        """Decode a fresh independent object."""
        return json.loads(self.body())


def common_prefix(a: Prepared, b: Prepared) -> int:
    """Count complete equal leading records in compatible documents."""
    return _overlap(a, b, False)[0]


def _lcp_bytes(a: bytes, b: bytes) -> int:
    """First mismatch in a pair of item frames, with bounded copies."""
    limit = min(len(a), len(b))
    pos = 0
    step = 32
    while pos < limit:
        stop = min(pos + step, limit)
        if not a.startswith(b[pos:stop], pos):
            # All bytes before pos have already been compared.
            while stop - pos > 16:
                middle = (pos + stop) // 2
                if a.startswith(b[pos:middle], pos):
                    pos = middle
                else:
                    stop = middle
            while pos < stop and a[pos] == b[pos]:
                pos += 1
            return pos
        pos = stop
        step = min(32768, step * 2)
    return limit


def _overlap(a: Prepared, b: Prepared, wire: bool = True) -> tuple[int, int]:
    if a._layout._key != b._layout._key:
        return 0, 0
    if a._layout is b._layout:
        shared = len(a._layout._prefix)
        size = a._layout.prefix_bytes
        pairs = zip(a._suffix, b._suffix)
    else:
        shared = 0
        size = len(a._layout._key[1])
        pairs = zip(chain(a._layout._prefix, a._suffix), chain(b._layout._prefix, b._suffix))
    for left, right in pairs:
        size += shared != 0  # comma before this item
        if left != right:
            return shared, size + _lcp_bytes(left, right) if wire else 0
        size += len(left)
        shared += 1
    if a.item_count == b.item_count:
        size += 2  # closing array and object
    return shared, size


def common_bytes(a: Prepared, b: Prepared) -> int:
    """Exact byte prefix including JSON syntax. Returns zero outside a partition."""
    return _overlap(a, b)[1]


def _permutation(order: Iterable[int], n: int) -> list[int]:
    ids = list(order)
    if len(ids) != n:
        raise ValueError("the order must contain one index per document")
    seen = bytearray(n)
    for index in ids:
        if type(index) is not int or not 0 <= index < n or seen[index]:
            raise ValueError("the order must be a permutation of the document indices")
        seen[index] = 1
    return ids


def restore(results: Sequence[_T], order: Iterable[int]) -> list[_T]:
    """Place results produced in planned order back in original input order."""
    ids = _permutation(order, len(results))
    output = list(results)
    for index, value in zip(ids, results):
        output[index] = value
    return output


def plan(
    records: Sequence[Prepared], *, window: int | None = None, mode: str = "bytes"
) -> list[int]:
    """Order independent documents, partitioned by scope and exact header.

    Windows are consecutive fixed-size slices. Each partition inside a window
    is visited once, in first-seen partition order. The default sorts compact
    record frames to maximize adjacent common bytes as well as whole items.
    'items' uses a generic traversal that only targets whole-item overlap.
    Each window is optimized independently, excluding the links between windows.
    """
    if window is not None and (type(window) is not int or window < 1):
        raise ValueError("window must be a positive integer or None")
    if mode not in ("bytes", "items"):
        raise ValueError("mode must be 'bytes' or 'items'")
    if mode == "items":
        if __package__:
            from .order import prefix_order
        else:
            from order import prefix_order

    step = window if window is not None else max(1, len(records))
    output = []
    for start in range(0, len(records), step):
        partitions = {}
        for index in range(start, min(len(records), start + step)):
            partitions.setdefault(records[index]._layout._key, []).append(index)
        for group in partitions.values():
            layout = records[group[0]]._layout
            same = all(records[i]._layout is layout for i in group)
            if mode == "bytes":
                if same:
                    output.extend(sorted(group, key=lambda i: records[i]._tail))
                else:
                    output.extend(sorted(group, key=lambda i: records[i].items))
            else:
                local = prefix_order([records[i]._suffix if same else records[i].items
                                      for i in group])
                output.extend(group[i] for i in local)
    return output


@dataclass(frozen=True, slots=True)
class Overlap:
    """Totals for the specified ordering. Only adjacent pairs contribute."""

    documents: int
    total_bytes: int
    total_items: int
    shared_bytes: int
    shared_items: int


def measure(records: Sequence[Prepared], order: Iterable[int] | None = None) -> Overlap:
    """Count adjacent byte and complete-item overlap without joining documents."""
    ids = range(len(records)) if order is None else _permutation(order, len(records))
    prev = None
    size = count = shared_bytes = shared_items = 0
    for index in ids:
        doc = records[index]
        size += len(doc)
        count += doc.item_count
        if prev is not None:
            shared, byte_count = _overlap(prev, doc)
            shared_items += shared
            shared_bytes += byte_count
        prev = doc
    return Overlap(len(records), size, count, shared_bytes, shared_items)
