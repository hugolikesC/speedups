"""A data-only record of whole-job choices. No code or timing log is loaded."""
from __future__ import annotations

import json
from struct import pack, unpack

from .accelerator import _stamp

_FORMAT = "speedups.profile.1"


def _text(value):
    if type(value) is not str:
        raise TypeError("expected a plain string")
    if not value:
        raise ValueError("profile names and revisions cannot be empty")
    value.encode("utf-8")
    return value


def _encode(label):
    kind = type(label)
    if label is None or kind is bool:
        return label
    if kind is str:
        try:
            label.encode("utf-8")
        except UnicodeEncodeError:
            return {"text": label.encode("utf-8", "surrogatepass").hex()}
        return label
    if kind is int:
        return {"int": hex(label)}
    if kind is tuple:
        return list(map(_encode, label))
    if kind is bytes:
        return {"bytes": label.hex()}
    if kind is float:
        return {"float": pack(">d", label).hex()}
    if kind is complex:
        return {"complex": pack(">dd", label.real, label.imag).hex()}
    raise TypeError("invalid group label")


def _decode(item):
    kind = type(item)
    if item is None or kind is bool or kind is str:
        return item
    if kind is list:
        return tuple(map(_decode, item))
    if kind is dict and len(item) == 1:
        (tag, value), = item.items()
        if type(value) is not str:
            raise ValueError("invalid label payload")
        if tag == "int":
            return int(value, 16)
        data = bytes.fromhex(value)
        if tag == "text":
            return data.decode("utf-8", "surrogatepass")
        if tag == "bytes":
            return data
        if tag == "float" and len(data) == 8:
            return unpack(">d", data)[0]
        if tag == "complex" and len(data) == 16:
            return complex(*unpack(">dd", data))
    raise ValueError("invalid saved group label")


def dump(decisions, revision, grouped):
    record = dict(format=_FORMAT, revision=_text(revision), grouped=grouped,
                  choices=[[_encode(label), _text(name)] for label, name in decisions])
    return json.dumps(record, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def load(data, revision, grouped, methods):
    expected = _text(revision)
    if type(data) is not bytes:
        raise TypeError("expected profile bytes")
    record = json.loads(data.decode("ascii"))
    if (type(record) is not dict or record.get("format") != _FORMAT or
            set(record) != {"format", "revision", "grouped", "choices"}):
        raise ValueError("unknown profile format")
    if record["revision"] != expected:
        raise ValueError("profile revision mismatch")
    if record["grouped"] is not grouped:
        raise ValueError("profile grouping mismatch")
    rows = record["choices"]
    if type(rows) is not list or not rows:
        raise ValueError("no saved choices")
    seen, decisions = set(), []
    for pair in rows:
        if type(pair) is not list or len(pair) != 2:
            raise ValueError("invalid saved choice")
        label, name = _decode(pair[0]), pair[1]
        key = _stamp(label)
        if key in seen or (not grouped and label is not None):
            raise ValueError("unexpected or duplicate group")
        if type(name) is not str or name not in methods:
            raise ValueError("missing implementation for a saved choice")
        seen.add(key)
        decisions.append((label, name))
    # Reject duplicate JSON keys, ambiguous encodings and accidental editing.
    if dump(decisions, expected, grouped) != data:
        raise ValueError("expected unchanged profile bytes")
    return decisions
