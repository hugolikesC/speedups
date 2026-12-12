"""Independent exact JSON oracle and deterministic differential checks.

The oracle uses the standard decoder, Decimal, then a whole-document profile
pass and a recursive schema walk. It never imports the optimized validator.
A check counts one final verdict, either direct or after feeding a stream.
Prefix and stickiness assertions are additional, uncounted conditions.
"""
import argparse
from copy import deepcopy
from io import BytesIO
from decimal import Decimal, InvalidOperation
import json
from random import Random

DEFAULT_LIMIT = 1 << 20


def _number(text):
    if len(text) > 256:
        raise ValueError('numeric token exceeds 256 bytes')
    exponent = text.lower().partition('e')[2]
    if exponent and abs(int(exponent)) > 10_000:
        raise ValueError('explicit exponent outside profile')
    return Decimal(text)


def _invalid_constant(token):
    raise ValueError('non-finite number')


def _unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError('duplicate decoded key')
        result[k] = v
    return result


def _profile(value, containers=0):
    """Check even the values of additional or unconstrained properties."""
    if isinstance(value, str):
        value.encode('utf-8', 'strict')
    elif isinstance(value, (list, dict)):
        if containers >= 64:
            raise ValueError('nesting limit')
        if isinstance(value, dict):
            for key in value:
                key.encode('utf-8', 'strict')
            value = value.values()
        for child in value:
            _profile(child, containers+1)


def _bound(expected):
    # Do not stringify arbitrary integers, which can exceed Python's digit
    # cap even when the same magnitude fits a short JSON exponent.
    return Decimal(str(expected)) if type(expected) is float else Decimal(expected)


def _same_scalar(actual, expected):
    if isinstance(actual, Decimal):
        return type(expected) in (int, float, Decimal) and actual == _bound(expected)
    return type(actual) is type(expected) and actual == expected


def _walk(s, v):
    kind = s['type']
    if kind == 'object':
        if not isinstance(v, dict) or not all(k in v for k in s.get('required', ())):
            return False
        fields = s.get('properties', {})
        for name, child in v.items():
            if name in fields:
                if not _walk(fields[name], child):
                    return False
            elif not s.get('additionalProperties', True):
                return False
    elif kind == 'array':
        if not isinstance(v, list):
            return False
        if not s.get('minItems', 0) <= len(v) <= s.get('maxItems', len(v)):
            return False
        if 'items' in s and not all(_walk(s['items'], item) for item in v):
            return False
    elif kind == 'string':
        if not isinstance(v, str):
            return False
        if not s.get('minLength', 0) <= len(v) <= s.get('maxLength', len(v)):
            return False
    elif kind in ('integer', 'number'):
        if not isinstance(v, Decimal):
            return False
        if kind == 'integer' and v != v.to_integral_value():
            return False
        if 'minimum' in s and v < _bound(s['minimum']):
            return False
        if 'maximum' in s and v > _bound(s['maximum']):
            return False
    elif kind == 'boolean':
        if type(v) is not bool:
            return False
    elif kind == 'null':
        if v is not None:
            return False
    else:
        raise ValueError('unsupported schema type')
    if 'enum' in s and not any(_same_scalar(v, item) for item in s['enum']):
        return False
    return 'const' not in s or _same_scalar(v, s['const'])


def oracle(schema, data, *, max_bytes=DEFAULT_LIMIT):
    """Check bytes against one well-formed schema in the supported subset."""
    if len(data) > max_bytes:
        return False
    try:
        # Decoding first avoids the byte decoder's UTF-16 and BOM detection.
        text = data.decode('utf-8', 'strict')
        value = json.loads(text, parse_float=_number, parse_int=_number,
                           parse_constant=_invalid_constant, object_pairs_hook=_unique)
        _profile(value)
    except (ValueError, RecursionError, InvalidOperation):
        return False
    return _walk(schema, value)


def _expect(actual, wanted, context):
    if actual is not wanted:
        raise AssertionError(f'{context} expected {wanted!r}, got {actual!r}')


def stream_check(validator, chunks, expected, early, label):
    """A False prefix must be permanent. No accepted input may lose a prefix."""
    stream = validator.stream(early=early)
    rejected = False
    for i, part in enumerate(chunks):
        result = stream.feed(part)
        if type(result) is not bool:
            raise AssertionError(f'{label} feed {i} returned a non-boolean')
        if rejected or expected:
            _expect(result, expected, f'{label} feed {i}')
        rejected |= not result
    if rejected:
        _expect(stream.feed(b''), False, f'{label} sticky rejection')
    _expect(stream.finish(), expected, f'{label} finish')
    return 1


def chunks(data, widths):
    """Split across token boundaries, including leading and trailing empties."""
    yield b''
    offset = i = 0
    while offset < len(data):
        size = widths[i % len(widths)]
        yield data[offset:offset+size]
        offset += size
        i += 1
    yield b''


def _json(value, escaped):
    return json.dumps(value, ensure_ascii=escaped, allow_nan=False,
                      separators=(',', ':')).encode('utf-8')


def _schema_pair(rng, depth):
    """Produce a schema and at least one accepting instance by construction."""
    scalars = ['number', 'integer', 'string', 'boolean', 'null']
    kind = rng.choice(scalars + (['array', 'object']*4 if depth else []))
    spec = {'type': kind}
    if kind == 'array':
        item, x = _schema_pair(rng, depth-1)
        spec.update(items=item, minItems=1, maxItems=3)
        return spec, [x]*rng.randint(1, 2)
    if kind == 'object':
        fields, values = {}, {}
        names = rng.sample(['', 'x', 'x/y', 'a"b', '\x00', 'λ', '🦉', 'e\u0301'], 2)
        for key in names:
            fields[key], values[key] = _schema_pair(rng, depth-1)
        spec.update(properties=fields, required=names[:rng.randint(1, 2)],
                    additionalProperties=rng.choice([True, False]))
        return spec, values
    if kind in ('integer', 'number'):
        value = rng.randint(-25, 25)
        if kind == 'number':
            value += 0.25
        spec.update(minimum=-30, maximum=30)
    elif kind == 'string':
        value = rng.choice(['', 'x', 'e\u0301', 'é', '\\\t\n', '🦉', '\u2028', '"\b'])
        spec.update(minLength=len(value), maxLength=len(value)+1)
    elif kind == 'boolean':
        value = rng.choice([True, False])
    else:
        value = None
    mode = rng.randrange(3)
    if mode == 1:
        spec['const'] = value
    if mode == 2:
        spec['enum'] = [value]
    return spec, value


def cases(seed=0x51A7):
    """Fixed-seed valid documents, near misses and unrelated values."""
    rng = Random(seed)
    decoys = [None, 0, True, False, 1.25, 'x', '🦉', {}, [], [1], {'x': 1}]
    for _ in range(32):
        schema, good = _schema_pair(rng, 3)
        data = _json(good, False)
        if not oracle(schema, data):
            raise AssertionError('generated witness invalid')
        values = [_json(x, False) for x in rng.sample(decoys, 5)]
        values.extend([data, _json(good, True), b' \r\n'+data+b'\t', data[:-1],
                       data+b'0', data+b' []'])
        if type(good) is dict:
            less = good.copy()
            del less[schema['required'][0]]
            values.extend([_json(less, True), _json(dict(good, extra=1), False)])
        elif type(good) is list:
            values.extend([b'[]', _json(good*4, False), _json(good+[None], False)])
        for _ in range(4):
            at = rng.randrange(len(data))
            replacement = rng.choice([b'\x80', b' ', b'\\', b'0', b']', b'"', b','])
            values.append(data[:at]+replacement+data[at+1:])
        # Preserve repetitions to exercise cached verdicts after intervening work.
        values.extend([data, data[:-1], data])
        yield schema, values


def _interleaved(validator, data, expectations, label):
    sessions = []
    for k, (item, verdict) in enumerate(zip(data, expectations)):
        split = len(item)//2
        stream = validator.stream(early=bool(k%2))
        flag = stream.feed(item[:split])
        if type(flag) is not bool or (verdict and not flag):
            raise AssertionError(f'{label} prefix {k}')
        sessions.append((stream, item[split:], verdict, flag))
    for item, verdict in zip(data, expectations):
        _expect(validator.validate(item), verdict, f'{label} intervening call')
    for stream, rest, verdict, flag in reversed(sessions):
        result = stream.feed(rest)
        if type(result) is not bool or (verdict and not result) or (not flag and result):
            raise AssertionError(f'{label} interleaved feed')
        _expect(stream.finish(), verdict, f'{label} interleaved finish')
    return 2*len(sessions)


def run(validator_class=None):
    """Return the count of exact whole-input and completed-stream checks."""
    if validator_class is None:
        if __package__:
            from .engine import Validator as validator_class
        else:
            from engine import Validator as validator_class
    count = 0
    for group, (schema, data) in enumerate(cases()):
        wanted = [oracle(schema, item) for item in data]
        options = [{}, dict(cache_bytes=96, max_entries=2),
                   dict(use_layout=False, cache_bytes=0)]
        for mode, kw in enumerate(options):
            instance = validator_class(deepcopy(schema), **kw)
            for i, (item, expected) in enumerate(zip(data, wanted)):
                label = f'schema {group}, input {i}, cache {mode}, {item[:64]!r}'
                _expect(instance.validate(item), expected, label)
                _expect(instance.validate(bytes(bytearray(item))), expected, label+' repeat')
                count += 2
                for early, widths in ((True, [1, 5, 3, 7]), (False, [2, 13, 4])):
                    count += stream_check(instance, chunks(item, widths), expected, early, label)
            count += _interleaved(instance, data[-4:], wanted[-4:], f'group {group}')
    return count


def _row_file_checks(validator_class, rows):
    """Compare bounded LF reading and all three local output modes in memory."""
    schema = {'type':'object','properties':{'k':{'type':'integer'}},'required':['k']}
    long_row = b'{"k":1,"text":"'+b'a'*65575+b'"}'
    samples = [b'', b'\n', b'\n\n', b'{}\n{"k":1}', b'{"k":1}\r\n{"k":3}\r\n',
               b'{"k":true}\n{"k":1.0}\n{"k":1,"k":2}\n', b'{"k":1}\n\x80\n{"k":2}',
               '{"k":1,"v":"🦉"}\n{"k":2,"v":"é"}'.encode(),
               long_row, b'{"k":4}\n'+long_row+b'\n\n{"k":5}\n']
    count = 0
    for limit in (0,1,6,7,8,16,64):
        for data in samples:
            # Splitting here is safe because all fixtures are bounded. LF
            # defines rows, so a preceding carriage return stays in the row.
            parts = data.split(b'\n')
            if not parts[-1]:
                parts.pop()
            expected = [oracle(schema, p, max_bytes=limit) for p in parts]
            clipped = [p if len(p)<=limit else None for p in parts]
            _expect(list(rows.lines(BytesIO(data),limit)) == clipped, True, 'LF framing')
            count += 1
            for mode in ('decisions','keep','summary'):
                target = BytesIO()
                actual = rows.process(validator_class(schema,max_bytes=limit), BytesIO(data),
                                      target, mode)
                _expect(actual == (len(parts),sum(expected)),True,'LF totals')
                result = target.getvalue()
                if mode == 'summary':
                    obj = json.loads(result)
                    metrics = (obj['rows'],obj['valid'],obj['invalid'])
                    _expect(metrics == (len(parts),sum(expected),expected.count(False)),
                            True,'summary counts')
                elif mode == 'keep':
                    accepted = b''.join(p+b'\n' for p,e in zip(parts,expected) if e)
                    _expect(result == accepted,True,'kept bytes')
                else:
                    decisions = b''.join(b'true\n' if e else b'false\n' for e in expected)
                    _expect(result == decisions,True,'row decisions')
                count += 1
    return count


def _horizons(validator_class):
    """Compare completed streams with the full oracle after prefix inspection ends."""
    spec = {'type':'object','properties':{'i':{'type':'integer','minimum':12},
            's':{'type':'string','maxLength':1}},'required':['i','s']}
    rows = [b'{"i":12,"s":"q"}', '{"i":1.2e1,"s":"🦉"}'.encode(),
            br'{"i":120e-1,"s":"\ud83e\udd89"}',
            b'{"i":12,"s":"xx"}', b'{"i":1.2,"s":"x"}', b'{"i":12,"s":"x"}[]',
            b'{"i":12,"s":"\xe2\x82"}', br'{"i":12,"s":"\ud83e"}', b'{"i":12',
            br'{"i":12,"s":"x","\u0069":13}', b'{', b'', b'0', b' '*65]
    count = 0
    for data in rows:
        v = validator_class(spec,max_bytes=64)
        expected = oracle(spec,data,max_bytes=64)
        for cap in range(len(data)+2):
            unlimited = v.stream()
            possible = unlimited.feed(data[:cap]) and len(data) <= 64
            for widths in ([1,2,4], [128]):
                stream = v.stream(horizon=cap)
                status = True
                for piece in chunks(data,widths):
                    new = stream.feed(piece)
                    if not status or expected:
                        _expect(new, expected, 'bounded prefix consistency')
                    status = new
                _expect(status, possible, 'bounded prefix vs unbounded prefix')
                _expect(stream.finish(),expected,'bounded complete verdict')
                count += 1
    return count


def _snapshot_checks(validator_class):
    """A caller may later edit its own schema without altering existing validators."""
    schema = {'type':'object','properties':{'k':{'type':'integer','enum':[1]}},
              'required':['k'],'additionalProperties':False}
    saved = deepcopy(schema)
    v = validator_class(schema)
    stream = v.stream()
    _expect(stream.feed(b'{"k":'),True,'initial stream')
    schema['properties']['k']['enum'][0] = 2
    schema['required'].clear()
    schema['additionalProperties'] = True
    count = 0
    for validator, rule in [(v,saved),(validator_class(schema),schema)]:
        for row in [b'{"k":1}',b'{"k":2}',b'{}',b'{"spare":0}']:
            expected = oracle(rule,row)
            _expect(validator.validate(row),expected,'schema snapshot')
            count += 1+stream_check(validator,chunks(row,[1]),expected,True,'schema snapshot')
    v.clear()
    _expect(stream.feed(b'1}'),True,'surviving stream')
    _expect(stream.finish(),True,'snapshot after cache clear')
    return count+1


def local_io():
    """Additional local row, bounded-prefix and schema snapshot comparisons."""
    if __package__:
        from .engine import Validator
        from . import rows
    else:
        from engine import Validator
        import rows
    return dict(row_checks=_row_file_checks(Validator,rows),
                bounded_streams=_horizons(Validator), snapshots=_snapshot_checks(Validator))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--io',action='store_true',help='also test local rows and bounded streams')
    args = parser.parse_args()
    print('differential verdicts', run())
    if args.io:
        print('local rows',local_io())
