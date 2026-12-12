"""Shared JSON value rules and deterministic UTF-8 serialization."""
import json
import math


def dumps(value):
    """Serialize an already validated JSON value without sorting its keys."""
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'),
                      allow_nan=False).encode('utf-8')


def _object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate JSON member name')
    return result


def _float(text):
    number = float(text)
    if not math.isfinite(number):
        raise ValueError('non-finite JSON number')
    return number


def loads(data):
    """Parse UTF-8 JSON with distinct object keys and finite Python floats."""
    if isinstance(data, (bytes, bytearray)):
        data = data.decode('utf-8')
    if type(data) is not str:
        raise TypeError('expected UTF-8 bytes or text')
    result = json.loads(data, object_pairs_hook=_object, parse_float=_float,
                        parse_constant=_float)
    # JSON escapes can introduce a lone surrogate even in well-formed UTF-8.
    if '\\u' in data or not data.isascii():
        validate(result)
    return result


def validate(value):
    """Reject host types silently coerced by json.dumps, and cyclic data."""
    active = set()

    def visit(v):
        kind = type(v)
        if v is None or kind in (bool, int):
            return
        if kind is str:
            v.encode('utf-8')
            return
        if kind is float:
            if not math.isfinite(v):
                raise ValueError('non-finite JSON number')
            return
        if kind not in (dict, list):
            raise TypeError('expected plain JSON values')
        marker = id(v)
        if marker in active:
            raise ValueError('circular JSON value')
        active.add(marker)
        if kind is dict:
            for name, child in v.items():
                if type(name) is not str:
                    raise TypeError('object keys must be strings')
                name.encode('utf-8')
                visit(child)
        else:
            for child in v:
                visit(child)
        active.remove(marker)

    visit(value)


def identity(value):
    """Hashable typed equality key, including signed zero and object order."""
    kind = type(value)
    if kind in (list, dict):
        return kind, dumps(value)
    if kind is float:
        return kind, value.hex()
    return kind, value
