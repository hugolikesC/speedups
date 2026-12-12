"""Lossless call identity for pure tools whose execution is already authorized."""

import math
from collections.abc import Callable
from itertools import chain
from struct import Struct

__all__ = ("call_key", "key_encoder", "validate_json")

_size = Struct(">Q").pack
_double = Struct(">d").pack


def _string(text: str, out: bytearray | None) -> None:
    try:
        data = text.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("strings must contain Unicode scalar values") from None
    if out is not None:
        out.extend(b"s")
        out.extend(_size(len(data)))
        out.extend(data)


def _walk(root: object, out: bytearray | None, sort_keys: bool) -> None:
    # Only ancestors matter for cycle detection. A second occurrence of a
    # completed subtree represents another copy of its JSON value.
    active = set()
    stack = [(None, iter((root,)))]
    while stack:
        parent, children = stack[-1]
        try:
            value = next(children)
        except StopIteration:
            stack.pop()
            if parent is not None:
                active.remove(parent)
            continue

        t = type(value)
        if value is None or t is bool:
            if out is not None:
                out.extend(b"n" if value is None else b"t" if value else b"f")
        elif t is str:
            _string(value, out)
        elif t is int:
            if out is not None:
                size = (value.bit_length() + 7) // 8
                out.extend(b"-" if value < 0 else b"+")
                out.extend(_size(size))
                out.extend(abs(value).to_bytes(size, "big"))
        elif t is float:
            if not math.isfinite(value):
                raise ValueError("floats must be finite")
            if out is not None:
                out.extend(b"d")
                out.extend(_double(value))
        elif t is list or t is dict:
            owner = id(value)
            if owner in active:
                raise ValueError("cyclic argument")
            active.add(owner)
            if t is list:
                items = iter(value)
            else:
                # Check before sorting. Even hostile keys must never be compared.
                if any(type(k) is not str for k in value):
                    raise ValueError("object keys must be built-in strings")
                pairs = value.items()
                items = chain.from_iterable(sorted(pairs) if sort_keys else pairs)
            if out is not None:
                out.extend(b"[" if t is list else b"{")
                out.extend(_size(len(value)))
            stack.append((owner, items))
        else:
            raise ValueError("expected a built-in JSON value")


def validate_json(value: object) -> None:
    """Validate a built-in JSON tree without constructing an identity key."""
    _walk(value, None, False)


def key_encoder(
    tool: str,
    version: str,
    scope: str,
    namespace: str,
    environment: str,
    *,
    order_insensitive: bool = False,
) -> Callable[[object], tuple[bytes, bytes]]:
    """Prepare once and return exact keys split into shared header and payload."""
    if type(order_insensitive) is not bool:
        raise ValueError("order_insensitive must be a bool")
    out = bytearray(b"TK\x01")
    out.append(int(order_insensitive))
    for field in (tool, version, scope, namespace, environment):
        if type(field) is not str or not field:
            raise ValueError("all five identifiers must be nonempty built-in strings")
        _string(field, out)
    header = bytes(out)

    def encode(arguments: object) -> tuple[bytes, bytes]:
        buffer = bytearray()
        _walk(arguments, buffer, order_insensitive)
        return header, bytes(buffer)

    return encode


def call_key(
    tool: str,
    version: str,
    scope: str,
    namespace: str,
    environment: str,
    arguments: object,
    *,
    order_insensitive: bool = False,
) -> bytes:
    """Encode all call fields exactly. The result contains the input data."""
    encode = key_encoder(tool, version, scope, namespace, environment,
                         order_insensitive=order_insensitive)
    return b"".join(encode(arguments))
