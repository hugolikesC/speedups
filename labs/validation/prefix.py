"""Conservative, incremental rejection of impossible UTF-8 JSON prefixes.

True means keep reading. Only final parsing and schema validation can accept
a row. Use one guard per stream and keep its normalized schema fixed.
Numbers are checked when a delimiter commits them. The fixed local
profile limits are applied even inside unconstrained child values.
"""

import codecs
from dataclasses import dataclass
from decimal import Decimal
from io import StringIO
import re


_UTF8 = codecs.getincrementaldecoder('utf-8')
_SPACE = re.compile(r'[ \t\r\n]+')
_SPECIAL = re.compile(r'["\\\x00-\x1f]')
# Common in-chunk fields need neither a partial-key buffer nor escape
# handling. Bound the speculative lookahead for a very long split string.
_FIELD = re.compile(r'([^"\\\x00-\x1f]*)"[ \t\r\n]*:[ \t\r\n]*(?:"([^"\\\x00-\x1f]*)")?')
_INTEGER = re.compile(r'-?(?:0|[1-9][0-9]{0,255})(?=[ \t\r\n,\]}])')
# A trailing comma commits every number and requires a following value.
# At most 255 digits leave room for the optional minus under the token cap.
_INTEGER_RUN = re.compile(r'(?:-?(?:0|[1-9][0-9]{0,254})[ \t\r\n]*,[ \t\r\n]*){2,128}')
_DIGITS = re.compile(r'[0-9]+')
_WS = ' \r\n\t'
_ESCAPED = {'"': '"', '\\': '\\', '/': '/', 'b': '\b', 'f': '\f',
            'n': '\n', 'r': '\r', 't': '\t'}
_WORDS = {'t': ('true', 'boolean', True), 'f': ('false', 'boolean', False),
          'n': ('null', 'null', None)}
_ANY = {}
_NUMERIC_LIMIT = 256
_EXP_LIMIT = 10000
_DEPTH_LIMIT = 64


class _Invalid(Exception):
    pass


@dataclass(slots=True)
class _Frame:
    schema: dict
    keys: set | None  # None identifies an array
    count: int = 0


def _matches(a, b):
    # Python's equality identifies True with 1 and False with 0.
    return isinstance(a, bool) == isinstance(b, bool) and a == b


def _permitted(schema, value):
    if 'const' in schema and not _matches(value, schema['const']):
        raise _Invalid
    if 'enum' in schema and not any(_matches(value, v) for v in schema['enum']):
        raise _Invalid


def _numeric(schema, value):
    if type(value) is Decimal and schema.get('type') == 'integer' and value:
        # No rounding or dependence on the current Decimal precision.
        _, digits, e = value.as_tuple()
        if e < 0 and (-e > len(digits) or any(digits[e:])):
            raise _Invalid
    if 'minimum' in schema and value < schema['minimum']:
        raise _Invalid
    if 'maximum' in schema and value > schema['maximum']:
        raise _Invalid
    _permitted(schema, value)


class PrefixGuard:
    """Process chunks in order, tracking the open containers and active token.

    The schema has one type per node, scalar enum/const, boolean
    additionalProperties and a single items schema. Extra object values
    still follow strict JSON syntax and duplicate-key rules.

    A finite horizon limits inspection to the first N bytes. Crossing it
    leaves the current token open. All further checks are left to the final
    validator. The result for a stream s then equals the unlimited guard's
    result on s[:N], regardless of chunk boundaries.
    """

    _group_integers = True  # The local benchmark also times the scalar path.

    def __init__(self, schema: dict, *, horizon: int | None = None):
        if horizon is not None and (type(horizon) is not int or horizon < 0):
            raise ValueError('horizon must be a nonnegative byte count or None')
        self._remaining = horizon
        self._decoder = _UTF8('strict')
        self._frames = []
        self._schema = schema
        self._state = 'value'
        self._failed = False

    @classmethod
    def _check_complete(cls, schema, text):
        """Validate one complete, strictly decoded input with an explicit stack.

        This rare fallback starts at byte zero with no horizon or stream
        state. Whitespace commits a terminal number, including its bounds.
        No other incomplete token can reach the done state by adding a space.
        """
        guard = cls(schema)
        try:
            guard._parse(text)
            if guard._state == 'number':
                guard._parse(' ')
        except _Invalid:
            return False
        return guard._state == 'done' and not guard._frames

    @property
    def exhausted(self) -> bool:
        """An owner can drop the guard after a successful bounded prefix."""
        return self._remaining == 0 and not self._failed

    def feed(self, chunk: bytes) -> bool:
        if self._failed:
            return False
        if not chunk or self._remaining == 0:
            return True
        if self._remaining is not None:
            if len(chunk) > self._remaining:
                chunk = chunk[:self._remaining]
            self._remaining -= len(chunk)
        try:
            # The decoder already handles partial characters. A single
            # ordinary byte can only yield one ordinary character or no
            # character yet, so it needs no additional string scan.
            if (len(chunk) == 1 and self._state == 'string'
                    and chunk[0] >= 32 and chunk[0] not in (34, 92)):
                value = self._decoder.decode(chunk)
                if value:
                    self._append(value)
                return True
            text = self._decoder.decode(chunk)
            self._parse(text)
            # Outside a raw string even an incomplete non-ASCII character
            # has no valid continuation in the JSON grammar.
            if self._state != 'string' and self._decoder.getstate()[0]:
                raise _Invalid
        except (UnicodeDecodeError, _Invalid):
            self._failed = True
        return not self._failed

    def _complete(self):
        if self._frames:
            parent = self._frames[-1]
            if parent.keys is None:
                parent.count += 1
            self._state = 'after'
        else:
            self._state = 'done'

    def _close(self, c):
        frame = self._frames.pop()
        if frame.keys is None:
            if c != ']' or frame.count < frame.schema.get('minItems', 0):
                raise _Invalid
        elif c != '}' or any(key not in frame.keys
                             for key in frame.schema.get('required', ())):
            raise _Invalid
        self._complete()

    def _another(self, frame):
        if frame.keys is None:
            if 'maxItems' in frame.schema and frame.count >= frame.schema['maxItems']:
                raise _Invalid
            self._schema = frame.schema.get('items', _ANY)
            self._state = 'value'
        else:
            if (not frame.schema.get('additionalProperties', True)
                    and len(frame.keys) >= len(frame.schema.get('properties', _ANY))):
                raise _Invalid
            self._state = 'key'

    def _begin(self, c):
        schema = self._schema
        expected = schema.get('type')
        if c == '{' or c == '[':
            if len(self._frames) >= _DEPTH_LIMIT:
                raise _Invalid
            kind = 'object' if c == '{' else 'array'
            if expected and expected != kind:
                raise _Invalid
            if 'const' in schema or 'enum' in schema:  # scalar schema values only
                raise _Invalid
            self._frames.append(_Frame(schema, set() if c == '{' else None))
            self._state = kind
        elif c == '"':
            if expected and expected != 'string':
                raise _Invalid
            self._start_string(False)
        elif c in _WORDS:
            word, kind, value = _WORDS[c]
            if expected and expected != kind:
                raise _Invalid
            _permitted(schema, value)
            self._word = word
            self._offset = 1
            self._state = 'literal'
        elif c == '-' or '0' <= c <= '9':
            if expected and expected not in ('number', 'integer'):
                raise _Invalid
            self._phase = c if c in '-0' else 'int'
            keep = (expected == 'integer' or 'minimum' in schema or 'maximum' in schema
                    or 'const' in schema or 'enum' in schema)
            self._parts = [c] if keep else None
            self._size = 1
            self._exponent = 0
            self._state = 'number'
        else:
            raise _Invalid

    def _number(self, text, i):
        start = i
        phase = self._phase
        while i < len(text):
            c = text[i]
            if '0' <= c <= '9':
                if phase == '0':
                    raise _Invalid
                if phase == '-' and c == '0':
                    phase = '0'
                else:
                    if phase in ('-', 'int'):
                        phase = 'int'
                    elif phase in ('.', 'frac'):
                        phase = 'frac'
                    else:
                        phase = 'exp'
                    end = _DIGITS.match(text, i, i+_NUMERIC_LIMIT+1).end()
                    if self._size + end - start > _NUMERIC_LIMIT:
                        raise _Invalid
                    if phase == 'exp':
                        # The explicit magnitude grows monotonically, even
                        # for negative exponents or leading zeroes.
                        self._exponent = self._exponent*10**(end-i) + int(text[i:end])
                        if self._exponent > _EXP_LIMIT:
                            raise _Invalid
                    i = end
                    continue
            elif c == '.' and phase in ('0', 'int'):
                phase = '.'
            elif c in 'eE' and phase in ('0', 'int', 'frac'):
                phase = 'e'
            elif c in '+-' and phase == 'e':
                phase = 'sign'
            elif c in ' \t\r\n,]}' and phase in ('0', 'int', 'frac', 'exp'):
                break
            else:
                raise _Invalid
            i += 1
        self._phase = phase
        self._size += i - start
        if self._size > _NUMERIC_LIMIT:
            raise _Invalid
        if self._parts is not None:
            self._parts.append(text[start:i])
        if i < len(text):
            if self._parts is not None:
                word = ''.join(self._parts)
                _numeric(self._schema, int(word) if phase in ('int', '0') else Decimal(word))
                self._parts = None
            self._complete()
        return i  # Keep a delimiter for the surrounding grammar.

    def _start_string(self, key):
        self._key = StringIO() if key else None
        self._high = 0
        self._length = 0
        self._choices = self._maximum = None
        if not key:
            schema = self._schema
            self._maximum = schema.get('maxLength')
            if 'const' in schema:
                value = schema['const']
                _permitted(schema, value)
                self._choices = [value] if isinstance(value, str) else []
            elif 'enum' in schema:
                self._choices = [x for x in schema['enum'] if isinstance(x, str)]
            if self._choices == []:
                raise _Invalid
        self._state = 'string'

    def _append(self, value):
        if self._key is not None:
            self._key.write(value)
            return
        n = self._length + len(value)
        if self._maximum is not None and n > self._maximum:
            raise _Invalid
        if self._choices is not None:
            self._choices = [word for word in self._choices
                             if word.startswith(value, self._length)]
            if not self._choices:
                raise _Invalid
        self._length = n

    def _end_string(self):
        if self._key is None:
            if self._length < self._schema.get('minLength', 0):
                raise _Invalid
            if self._choices is not None and not any(
                    len(word) == self._length for word in self._choices):
                raise _Invalid
            self._complete()
            return
        key = self._key.getvalue()
        self._key = None
        self._member(key)

    def _member(self, key):
        frame = self._frames[-1]
        props = frame.schema.get('properties', _ANY)
        if key in frame.keys or (
                key not in props and not frame.schema.get('additionalProperties', True)):
            raise _Invalid
        frame.keys.add(key)
        self._schema = props.get(key, _ANY)
        self._state = 'colon'

    def _field(self, match):
        self._member(match[1])
        value = match[2]
        if value is None:
            self._state = 'value'
            return
        schema = self._schema
        if (schema.get('type', 'string') != 'string'
                or len(value) < schema.get('minLength', 0)
                or len(value) > schema.get('maxLength', len(value))):
            raise _Invalid
        _permitted(schema, value)
        self._complete()

    def _hex(self, c):
        if c not in '0123456789abcdefABCDEF':
            raise _Invalid
        self._code = 16*self._code + int(c, 16)
        self._needed -= 1
        if self._needed:
            return
        code = self._code
        if self._high:
            if not 0xDC00 <= code <= 0xDFFF:
                raise _Invalid
            code = 0x10000 + ((self._high - 0xD800) << 10) + code - 0xDC00
            self._high = 0
        elif 0xD800 <= code <= 0xDBFF:
            self._high = code
            self._state = 'low'
            return
        elif 0xDC00 <= code <= 0xDFFF:
            raise _Invalid
        self._append(chr(code))
        self._state = 'string'

    def _parse(self, text):
        i = 0
        while i < len(text):
            state = self._state
            if state == 'number':
                i = self._number(text, i)
                continue
            if state == 'string':
                match = _SPECIAL.search(text, i)
                if not match:
                    self._append(text[i:])
                    return
                if match.start() > i:
                    self._append(text[i:match.start()])
                i = match.end()
                if match[0] == '"':
                    self._end_string()
                elif match[0] == '\\':
                    self._state = 'escape'
                else:
                    raise _Invalid
                continue

            c = text[i]
            i += 1
            if state == 'literal':
                if c != self._word[self._offset]:
                    raise _Invalid
                self._offset += 1
                if self._offset == len(self._word):
                    self._complete()
            elif state == 'hex':
                self._hex(c)
            elif state == 'low':
                if c != '\\':
                    raise _Invalid
                self._state = 'escape'
            elif state == 'escape':
                if c == 'u':
                    self._state = 'hex'
                    self._needed = 4
                    self._code = 0
                elif not self._high and c in _ESCAPED:
                    self._append(_ESCAPED[c])
                    self._state = 'string'
                else:
                    raise _Invalid
            elif c in _WS:
                if i < len(text) and text[i] in _WS:
                    i = _SPACE.match(text, i).end()
                continue
            elif state == 'value':
                numeric = '0' <= c <= '9' or c == '-'
                if (numeric and self._group_integers
                        and self._frames and self._frames[-1].keys is None
                        and len(self._schema) <= 1
                        and self._schema.get('type', 'number') in ('integer', 'number')
                        and (run := _INTEGER_RUN.match(text, i-1, i+4095))):
                    # No per-item bounds, enum or const. The grammar commits
                    # the whole run in the same array without changing depth.
                    frame = self._frames[-1]
                    frame.count += text.count(',', i-1, run.end())
                    i = run.end()
                    self._another(frame)
                    continue
                # A numeric literal cannot be committed at a chunk boundary.
                # This shortcut requires a visible delimiter after the integer.
                if numeric and (m := _INTEGER.match(text, i-1)):
                    if (len(m[0]) > _NUMERIC_LIMIT or
                            self._schema.get('type', 'number') not in ('integer', 'number')):
                        raise _Invalid
                    # Normalized numeric nodes always carry a type. A
                    # type-only or unconstrained node needs no conversion.
                    if len(self._schema) > 1:
                        _numeric(self._schema, int(m[0]))
                    i = m.end()
                    self._complete()
                else:
                    self._begin(c)
            elif state == 'colon':
                if c != ':':
                    raise _Invalid
                self._state = 'value'
            elif state in ('array', 'object'):
                if c in ']}':
                    self._close(c)
                else:
                    self._another(self._frames[-1])
                    i -= 1
            elif state == 'key':
                if c != '"':
                    raise _Invalid
                match = _FIELD.match(text, i, i+128)
                if match:
                    self._field(match)
                    i = match.end()
                else:
                    self._start_string(True)
            elif state == 'after':
                if c == ',':
                    self._another(self._frames[-1])
                elif c in ']}':
                    self._close(c)
                else:
                    raise _Invalid
            else:  # A second value after a completed root.
                raise _Invalid
