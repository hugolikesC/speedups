"""A deliberately small schema language for local JSON rows."""
from __future__ import annotations

from decimal import Decimal, DecimalException
import json
import re

MAX_DEPTH = 64
_NUMBER_TYPES = (int, Decimal)
_SURROGATE = re.compile('[\ud800-\udfff]')
_FIELDS = {
    'object': {'properties', 'additionalProperties', 'required'},
    'array': {'items', 'minItems', 'maxItems'},
    'string': {'minLength', 'maxLength'},
    'integer': {'minimum', 'maximum'},
    'number': {'minimum', 'maximum'},
    'boolean': set(),
    'null': set(),
}
_MISSING = object()
_COMMON = {'type', 'enum', 'const'}


def natural(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f'{label} requires a nonnegative integer')
    return value


def valid_text(text):
    return text.isascii() or _SURROGATE.search(text) is None


def _number(x):
    if type(x) is int:
        return x
    if type(x) is float:
        x = Decimal(str(x))
    if type(x) is Decimal and x.is_finite():
        return x
    raise ValueError('expected a finite schema number')


def _scalar(x):
    if x is None or type(x) is bool:
        return x
    if type(x) is str:
        if not valid_text(x):
            raise ValueError('schema text contains a surrogate')
        return x
    return _number(x)


def normalize(source, depth=0):
    """Copy the schema recursively, check every keyword and freeze scalar values."""
    if depth > MAX_DEPTH or type(source) is not dict:
        raise ValueError('schema must be a finite tree of dictionaries')
    kind = source.get('type')
    if type(kind) is not str or kind not in _FIELDS:
        raise ValueError('missing or unknown schema type')
    extra = source.keys() - _COMMON - _FIELDS[kind]
    if extra:
        raise ValueError(f'unsupported keyword for {kind} schema')
    copy = {'type': kind}
    if 'const' in source:
        copy['const'] = _scalar(source['const'])
    if 'enum' in source:
        values = source['enum']
        if type(values) is not list or not values:
            raise ValueError('enum requires a nonempty list of scalars')
        copy['enum'] = [_scalar(x) for x in values]
    if kind == 'object':
        fields = source.get('properties', {})
        required = source.get('required', [])
        extra = source.get('additionalProperties', True)
        if type(fields) is not dict or type(required) is not list or type(extra) is not bool:
            raise ValueError('invalid object schema')
        if any(type(k) is not str or not valid_text(k) for k in (*fields, *required)):
            raise ValueError('invalid property name')
        if len(required) != len(set(required)):
            raise ValueError('repeated required property')
        copy.update(properties={k: normalize(v, depth+1) for k, v in fields.items()},
                    required=list(required), additionalProperties=extra)
    if 'items' in source:
        copy['items'] = normalize(source['items'], depth+1)
    for key in ('minLength', 'maxLength', 'minItems', 'maxItems'):
        if key in source:
            copy[key] = natural(source[key], key)
    for key in ('minimum', 'maximum'):
        if key in source:
            copy[key] = _number(source[key])
    return copy


def _reject(token):
    raise ValueError('nonfinite JSON number')


def _integer(token):
    if len(token) > 256:
        raise ValueError('oversized JSON number')
    return int(token)


def _decimal(token):
    if len(token) > 256:
        raise ValueError('oversized JSON number')
    if 'e' in token or 'E' in token:
        if abs(int(token.lower().rsplit('e', 1)[1])) > 10000:
            raise ValueError('exponent outside JSON profile')
    return Decimal(token)


def _object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate decoded property')
    return result


def decoder():
    return json.JSONDecoder(parse_int=_integer, parse_float=_decimal,
                            parse_constant=_reject, object_pairs_hook=_object)


PARSE_ERRORS = (ValueError, RecursionError, DecimalException)


def _same(a, b):
    return (type(a) is bool) == (type(b) is bool) and a == b


def _integral(x):
    if type(x) is int or not x:
        return True
    _, digits, e = x.as_tuple()
    return e >= 0 or (-e <= len(digits) and not any(digits[e:]))


class Node:
    """Compiled checks for a schema or for an unconstrained child value."""

    __slots__ = ('fields', 'item', 'check')

    def __init__(self, s):
        self.fields = {}
        self.item = None
        if s is None:
            self.check = _profile
            return
        kind = s['type']
        if kind == 'object':
            fields = self.fields = {k: Node(spec) for k, spec in s['properties'].items()}
            required = frozenset(s['required'])
            extra = s['additionalProperties']

            def check(v, d):
                if type(v) is not dict or d >= MAX_DEPTH or not required.issubset(v):
                    return False
                for k, value in v.items():
                    test = fields.get(k)
                    if test is None:
                        if not extra or not valid_text(k) or not _profile(value, d+1):
                            return False
                    elif not test.check(value, d+1):
                        return False
                return True
            if not extra and required == fields.keys():
                # A closed record permits a single lookup per named child.
                tests = tuple((key, child.check) for key, child in fields.items())
                count = len(tests)

                def check(v, d):
                    if type(v) is not dict or len(v) != count or d >= MAX_DEPTH:
                        return False
                    for name, test in tests:
                        if not test(v.get(name, _MISSING), d+1):
                            return False
                    return True
        elif kind == 'array':
            item = self.item = Node(s.get('items'))
            low, high = s.get('minItems', 0), s.get('maxItems')

            def check(v, d):
                if type(v) is not list or d >= MAX_DEPTH or len(v) < low:
                    return False
                if high is not None and len(v) > high:
                    return False
                for x in v:
                    if not item.check(x, d+1):
                        return False
                return True
        elif kind == 'string':
            low, high = s.get('minLength', 0), s.get('maxLength')

            def check(v, d):
                return (type(v) is str and len(v) >= low and
                        (high is None or len(v) <= high) and valid_text(v))
        elif kind in ('integer', 'number'):
            low, high = s.get('minimum'), s.get('maximum')
            integral = kind == 'integer'

            def check(v, d):
                return (type(v) in _NUMBER_TYPES and (not integral or _integral(v))
                        and (low is None or v >= low) and (high is None or v <= high))
        elif kind == 'boolean':
            def check(v, d):
                return type(v) is bool
        else:
            def check(v, d):
                return v is None
        if 'const' in s or 'enum' in s:
            allowed = s.get('enum', [s.get('const')])
            if 'const' in s:
                allowed = [x for x in allowed if _same(x, s['const'])]
            if kind in ('object', 'array'):
                self.check = lambda v, d: False
            else:
                if kind == 'boolean':
                    allowed = [x for x in allowed if type(x) is bool]
                elif kind in ('integer', 'number'):
                    allowed = [x for x in allowed if type(x) in _NUMBER_TYPES]
                choices = frozenset(allowed)
                self.check = lambda v, d: check(v, d) and v in choices
        else:
            self.check = check

    def child(self, key):
        return (self.item or ANY) if key is None else self.fields.get(key, ANY)


def _profile(value, d):
    if type(value) is str:
        return valid_text(value)
    if type(value) is dict:
        return (d < MAX_DEPTH and
                all(valid_text(k) and _profile(v, d+1) for k, v in value.items()))
    if type(value) is list:
        return d < MAX_DEPTH and all(_profile(x, d+1) for x in value)
    return True


ANY = Node(None)
