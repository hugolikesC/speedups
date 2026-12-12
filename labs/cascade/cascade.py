"""An optional bounded JSON interface for the ordinary Python Table."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable

if __package__:
    from .grouping import TooManyGroups
    from .range_group import RangeGroups
    from .table import CountPlan, FilterPlan, GroupPlan, Table
else:
    from grouping import TooManyGroups
    from range_group import RangeGroups
    from table import CountPlan, FilterPlan, GroupPlan, Table


Scalar = bool | int | str
Result = list[dict[str, Scalar]]
PROTOCOL = "cascade.v1"
MAX_REQUEST_BYTES = 16_384
MAX_OUTPUT_BYTES = 65_536
MAX_INTEGER = (1 << 53) - 1
MAX_STRING = 512
MAX_COLUMNS = 32
MAX_CLAUSES = 16
MAX_RESULTS = 256
_DATASET = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}")
_COLUMN = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")
_SURROGATE = re.compile(r"[\ud800-\udfff]")
_TOOLS = frozenset(("filter", "group"))
_ENVELOPE = frozenset(("protocol", "tool", "dataset", "args"))
_FILTER = frozenset(("where", "select", "limit"))
_GROUP = frozenset(("where", "group_by", "sum_field"))
_ENCODER = json.JSONEncoder(ensure_ascii=False, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True, slots=True)
class Decision:
    """A fresh result, including [] on an empty success, or None on decline."""

    reason: str
    output: Result | None

    @property
    def local(self) -> bool:
        return self.output is not None


class _Invalid(ValueError):
    """Malformed or unsupported query."""

    def __init__(self, reason="invalid_request"):
        self.reason = reason
        super().__init__(reason)


class OutputLimit(ValueError):
    """The complete result would exceed a bounded query's output limits."""


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise _Invalid
        obj[key] = value
    return obj


def _integer(token: str) -> int:
    # Bound conversion work before int(), including on Python versions where
    # an application has changed the interpreter's digit limit.
    if token == "-0" or len(token) > 17:
        raise _Invalid
    number = int(token)
    if not -MAX_INTEGER <= number <= MAX_INTEGER:
        raise _Invalid
    return number


def _reject_number(token):
    raise _Invalid


def _scalar(value, kind) -> bool:
    if type(value) is not kind:
        return False
    if kind is str:
        return len(value) <= MAX_STRING and not _SURROGATE.search(value)
    if kind is int:
        return -MAX_INTEGER <= value <= MAX_INTEGER
    return kind is bool


def _fields(names, allowed) -> bool:
    return (
        type(names) in (list, tuple)
        and len(names) <= len(allowed)
        and all(type(name) is str and name in allowed for name in names)
        and len(set(names)) == len(names)
    )


def _parse(raw: str) -> dict:
    if type(raw) is not str or len(raw) > MAX_REQUEST_BYTES:
        raise _Invalid
    if len(raw.encode("utf-8")) > MAX_REQUEST_BYTES:
        raise _Invalid
    return json.loads(
        raw,
        object_pairs_hook=_unique,
        parse_int=_integer,
        parse_float=_reject_number,
        parse_constant=_reject_number,
    )


def _object(obj, keys):
    return (
        type(obj) is dict
        and len(obj) == len(keys)
        and all(type(key) is str for key in obj)
        and obj.keys() == keys
    )


def _conditions(where, schema):
    if type(where) is not list or len(where) > MAX_CLAUSES:
        raise _Invalid
    clauses = []
    for clause in where:
        if type(clause) is not list or len(clause) != 3:
            raise _Invalid
        field, op, value = clause
        if type(field) is not str or field not in schema or type(op) is not str:
            raise _Invalid
        kind = schema[field]
        if not _scalar(value, kind):
            raise _Invalid
        if op not in ("eq", "ne") and not (kind is int and op in ("lt", "le", "gt", "ge")):
            raise _Invalid
        clauses.append((field, op, value))
    return tuple(clauses)


def _fits(output: Result) -> bool:
    if not output:
        return True
    # Identical keys across all rows. Each ASCII key is at most 64 bytes and
    # each scalar takes at most 6 bytes per character plus two quotes. Skip
    # serialization only when this conservative bound proves the result fits.
    per_cell = 64 + 4 + 6 * MAX_STRING + 2
    if 1 + len(output) * (3 + len(output[0]) * per_cell) <= MAX_OUTPUT_BYTES:
        return True
    # For n >= 1, brackets and commas contribute 1+n bytes. Encode a single
    # object at a time so a rejected result never needs a huge JSON buffer.
    remaining = MAX_OUTPUT_BYTES - 1
    for row in output:
        remaining -= 1 + len(_ENCODER.encode(row).encode("utf-8"))
        if remaining < 0:
            return False
    return True


@dataclass(frozen=True, slots=True)
class BoundedPlan:
    """A versioned, size-limited plan over a particular table snapshot."""

    _plan: FilterPlan | GroupPlan

    def execute(self) -> Result:
        try:
            output = self._plan.execute()
        except TooManyGroups as error:
            raise OutputLimit("Too many groups") from error
        if isinstance(self._plan, GroupPlan):
            for group in output:
                if group["count"] > MAX_INTEGER or abs(group.get("sum", 0)) > MAX_INTEGER:
                    raise OutputLimit("Integer result outside the supported range")
        if not _fits(output):
            raise OutputLimit("Result exceeds the encoded size limit")
        return output


def _bounded_rows(rows):
    if isinstance(rows, (str, bytes, bytearray, dict, MappingProxyType)):
        raise ValueError('Expected an iterable of row dicts')
    for row in rows:
        if type(row) is not dict or any(not _scalar(v, type(v)) for v in row.values()):
            raise ValueError("Invalid bounded table row")
        yield row


class Cascade:
    """Opt-in strict adapter for a single, application-selected snapshot.

    Native callers can use Table directly. This adapter adds a versioned
    envelope, exact JSON types, input/output limits and operation allowlists.
    """

    __slots__ = ("_dataset", "_enabled", "_schema", "_table")

    def __init__(
        self,
        *,
        dataset: str,
        schema: dict[str, type],
        rows: Iterable[dict[str, Scalar]],
        indexed=(),
        enabled=(),
        monotone=(),
        ranged=(),
        windows=(),
    ):
        if type(dataset) is not str or not _DATASET.fullmatch(dataset):
            raise ValueError("Invalid dataset identifier")
        if type(schema) is not dict or not 1 <= len(schema) <= MAX_COLUMNS:
            raise ValueError("Expected a nonempty bounded schema")
        if any(type(field) is not str or not _COLUMN.fullmatch(field) for field in schema):
            raise ValueError("Invalid column name")
        if not _fields(enabled, _TOOLS):
            raise ValueError("Invalid tool allowlist")
        self._dataset = dataset
        self._enabled = frozenset(enabled)
        self._schema = MappingProxyType(schema.copy())
        self._table = Table(
            _bounded_rows(rows), schema=schema, indexed=indexed, monotone=monotone,
            ranged=ranged, windows=windows
        )

    def prepare(self, query: dict) -> BoundedPlan:
        """Compile an application-provided JSON-shaped object. No raw byte cap."""
        if (
            not _object(query, _ENVELOPE)
            or type(query["protocol"]) is not str
            or query["protocol"] != PROTOCOL
            or type(query["dataset"]) is not str
            or type(query["tool"]) is not str
        ):
            raise _Invalid
        if query["dataset"] != self._dataset:
            raise _Invalid("wrong_dataset")
        tool, args = query["tool"], query["args"]
        if tool not in self._enabled:
            raise _Invalid("disabled")
        if tool == "filter":
            if not _object(args, _FILTER):
                raise _Invalid
            select, limit = args["select"], args["limit"]
            if type(select) is not list or not select or not _fields(select, self._schema):
                raise _Invalid
            if type(limit) is not int or not 0 <= limit <= MAX_RESULTS:
                raise _Invalid
            where = _conditions(args["where"], self._schema)
            plan = self._table.prepare_filter(where=where, select=select, limit=limit)
        else:
            if not _object(args, _GROUP):
                raise _Invalid
            group_by, sum_field = args["group_by"], args["sum_field"]
            if type(group_by) is not str or group_by not in self._schema:
                raise _Invalid
            if sum_field is not None and (
                type(sum_field) is not str or self._schema.get(sum_field) is not int
            ):
                raise _Invalid
            where = _conditions(args["where"], self._schema)
            plan = self._table.prepare_group(
                group_by, sum_field, where=where, max_groups=MAX_RESULTS
            )
        return BoundedPlan(plan)

    def try_local(self, raw: str, *, trusted: bool = False) -> Result | None:
        """Return None on decline. Test with 'is None', never by truthiness."""
        return self.decide(raw, trusted=trusted).output

    def decide(self, raw: str, *, trusted: bool = False) -> Decision:
        """Apply the JSON contract. Only application code can set trusted."""
        if trusted is not True:
            return Decision("untrusted", None)
        if not self._enabled:
            return Decision("disabled", None)
        try:
            request = _parse(raw)
        except (ValueError, RecursionError):
            return Decision("invalid_request", None)
        try:
            result = self.prepare(request).execute()
        except _Invalid as error:
            return Decision(error.reason, None)
        except OutputLimit:
            return Decision("output_limit", None)
        return Decision("local", result)
