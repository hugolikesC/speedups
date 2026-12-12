"""Deterministic local JSON workloads and a schema-specialized standard decoder.

cases() yields name, schema, input byte strings and expected decisions. Build
the inputs before measuring. For repeated validation prepare_baseline(schema)
returns one validator with no document cache. baseline(schema, data) includes
schema setup and is useful for one-off checks. prepare_reusing_decoder(schema)
also amortizes the JSONDecoder construction. Schemas must be well formed.
"""
from decimal import Decimal, InvalidOperation
import json
import re


def _pairs(entries):
    obj = dict(entries)
    if len(obj) != len(entries):
        raise ValueError('duplicate decoded key')
    return obj


def _integer(token):
    if len(token) > 256:
        raise ValueError('long integer')
    return int(token)


def _decimal(token):
    if len(token) > 256:
        raise ValueError('long decimal')
    if 'e' in token or 'E' in token:
        if abs(int(token.lower().split('e')[1])) > 10_000:
            raise ValueError('exponent bound')
    return Decimal(token)


def _reject(token):
    raise ValueError('nonfinite constant')


# Strict UTF-8 excludes literal surrogate code points. The JSON decoder can
# still produce one from an unpaired escape. Check decoded values in that case.
_SURROGATE_ESCAPE = re.compile(r'\\u[dD][89a-fA-F]')


def _unicode(value):
    if type(value) is str:
        value.encode('utf-8')
    elif type(value) is dict:
        for name, item in value.items():
            name.encode('utf-8')
            _unicode(item)
    elif type(value) is list:
        for item in value:
            _unicode(item)


def _unconstrained(value, depth):
    if type(value) is dict:
        value = value.values()
    elif type(value) is not list:
        return True
    if depth >= 64:
        return False
    for item in value:
        if not _unconstrained(item, depth+1):
            return False
    return True


def _scalar_key(v):
    # Preserve the distinction between true and 1 throughout set operations.
    if type(v) in (int, Decimal):
        return int, v
    if type(v) is float:
        return int, Decimal(str(v))
    return type(v), v


def _allowed(schema, kind):
    limit = None
    if 'enum' in schema:
        limit = {_scalar_key(v) for v in schema['enum']}
    if 'const' in schema:
        fixed = {_scalar_key(schema['const'])}
        limit = fixed if limit is None else limit & fixed
    if limit is None:
        return None
    tag = {'null': type(None), 'boolean': bool, 'integer': int,
           'number': int, 'string': str}.get(kind)
    return frozenset(x for t, x in limit if t is tag)


_MISSING = object()


def _compile(schema):
    kind = schema['type']
    allowed = _allowed(schema, kind)
    if allowed is not None and not allowed:
        return lambda x, d: False
    if kind == 'object':
        fields = {k: _compile(s) for k, s in schema.get('properties', {}).items()}
        required = frozenset(schema.get('required', ()))
        extra = schema.get('additionalProperties', True)
        # For a closed record, length plus one lookup per declared field
        # verifies every required name and rules out additional properties.
        if not extra and required == fields.keys():
            checks = tuple(fields.items())
            size = len(checks)

            def closed(x, d):
                if type(x) is not dict or len(x) != size or d >= 64:
                    return False
                d += 1
                for key, test in checks:
                    if not test(x.get(key, _MISSING), d):
                        return False
                return True

            return closed

        def record(x, d):
            if type(x) is not dict or d >= 64 or not required.issubset(x):
                return False
            for key, value in x.items():
                test = fields.get(key)
                if test is None:
                    if not extra or not _unconstrained(value, d+1):
                        return False
                elif not test(value, d+1):
                    return False
            return True

        return record
    if kind == 'array':
        test = _compile(schema['items']) if 'items' in schema else _unconstrained
        low, high = schema.get('minItems', 0), schema.get('maxItems')

        def array(x, d):
            if type(x) is not list or d >= 64 or len(x) < low:
                return False
            if high is not None and len(x) > high:
                return False
            for item in x:
                if not test(item, d+1):
                    return False
            return True

        return array
    if kind == 'string':
        low, high = schema.get('minLength', 0), schema.get('maxLength')
        if not low and high is None:
            if allowed is None:
                return lambda x, d: type(x) is str
            return lambda x, d: type(x) is str and x in allowed

        def string(x, d):
            return (type(x) is str and len(x) >= low and
                    (high is None or len(x) <= high) and (allowed is None or x in allowed))

        return string
    if kind in ('integer', 'number'):
        whole = kind == 'integer'

        def bound(k):
            x = schema.get(k)
            return Decimal(str(x)) if type(x) is float else x

        low, high = bound('minimum'), bound('maximum')

        def number(x, d):
            if type(x) is not int:
                if type(x) is not Decimal or (whole and x != x.to_integral_value()):
                    return False
            return ((low is None or x >= low) and (high is None or x <= high)
                    and (allowed is None or x in allowed))

        return number
    if kind == 'boolean':
        if allowed is None:
            return lambda x, d: type(x) is bool
        return lambda x, d: type(x) is bool and x in allowed
    if kind == 'null':
        return lambda x, d: x is None
    raise ValueError(f'unsupported schema type {kind!r}')


def _validator(schema, decode, max_bytes):
    test = _compile(schema)

    def validate(data):
        if not isinstance(data, bytes) or len(data) > max_bytes:
            return False
        try:
            text = data.decode('utf-8')
            obj = decode(text)
            if '\\u' in text and _SURROGATE_ESCAPE.search(text):
                _unicode(obj)
            return test(obj, 0)
        except (ValueError, RecursionError, InvalidOperation):
            return False

    return validate


def _loads(text):
    return json.loads(text, object_pairs_hook=_pairs, parse_int=_integer,
                      parse_float=_decimal, parse_constant=_reject)


def prepare_baseline(schema, *, max_bytes=1 << 20):
    """Use json.loads with compiled semantic checks and no document cache."""
    return _validator(schema, _loads, max_bytes)


def prepare_reusing_decoder(schema, *, max_bytes=1 << 20):
    """Reuse the standard decoder and compiled checks, always reparsing each row."""
    decoder = json.JSONDecoder(object_pairs_hook=_pairs, parse_int=_integer,
                               parse_float=_decimal, parse_constant=_reject)
    return _validator(schema, decoder.decode, max_bytes)


def baseline(schema, data):
    """One document, including compilation. For a batch use prepare_baseline."""
    return prepare_baseline(schema)(data)


def _record(**fields):
    return dict(type='object', properties=fields, required=list(fields),
                additionalProperties=False)


def _text(n):
    return dict(type='string', minLength=1, maxLength=n)


def _count(n):
    return dict(type='integer', minimum=0, maximum=n)


def _wire(row, *, escaped=False):
    return json.dumps(row, ensure_ascii=escaped, allow_nan=False,
                      separators=(',', ':')).encode('utf-8')


def _repeat(raw, count):
    # Distinct buffers deny an accidental identity-only success.
    return [memoryview(raw).tobytes() for _ in range(count)]


def _telemetry(i):
    return dict(station=f'station-{i % 7:02}', sequence=10_000+i,
                reading=round(19+(i % 43)/20, 2), unit='°C', calibrated=bool(i % 3),
                alarm=None)


def _telemetry_schema():
    return _record(station=_text(16), sequence=_count(1_000_000),
                   reading=dict(type='number', minimum=-50, maximum=100),
                   unit=dict(type='string', const='°C'), calibrated=dict(type='boolean'),
                   alarm=dict(type='null'))


def _delivery(i):
    return dict(load=f'crate-{i:05}', route='Δ to Ω', tags=['fragile', '📦'],
                stops=[dict(bay=f'shed-{(i+j) % 26}', minutes=(5*i+j) % 128)
                       for j in range(3)], complete=bool(i % 2))


def _delivery_schema():
    stop = _record(bay=_text(20), minutes=_count(1440))
    return _record(load=_text(20), route=_text(32),
                   tags=dict(type='array', items=_text(12), minItems=1, maxItems=4),
                   stops=dict(type='array', items=stop, minItems=1, maxItems=8),
                   complete=dict(type='boolean'))


_BINS = 32


def _inventory_schema(width=_BINS):
    bound = max(64, width)
    stock = _record(part=_text(24), rack=_text(12), count=_count(10_000),
                    active=dict(type='boolean'),
                    weight_kg=dict(type='number', minimum=0, maximum=100),
                    labels=dict(type='array', items=_text(24), minItems=1, maxItems=3),
                    lot=_record(batch=_text(16), status=dict(type='string',
                                enum=['stocked', 'checked', 'held'])))
    audit = _record(row_count=_count(bound), elapsed_ms=_count(100_000), verified=dict(type='boolean'))
    return _record(format=dict(type='string', const='stock-v2'), capture=_count(1_000_000),
                   depot=_text(8), bins=dict(type='array', items=stock, minItems=1, maxItems=bound),
                   audit=audit)


def _bin(j):
    families = ('gasket', 'sleeve', 'roller', 'flange', 'spacer')
    return dict(part=f'{families[j % 5]}-{j:06}', rack=f'T-{j % 32:02}',
                count=(17*j+31) % 1024, active=bool(j % 7),
                weight_kg=round(0.5+(j % 251)/100, 2),
                labels=['machined' if j % 2 else 'cast', f'size-{j % 17:02}'],
                lot=dict(batch=f'B{j:06}', status='stocked'))


def _inventory(i=0, *, style='fixed', width=_BINS):
    base = i*width if style == 'fresh' else 0
    bins = [_bin(base+j) for j in range(width)]
    if style == 'moving':
        pos = (13*i+5) % width
        bins[pos]['lot']['status'] = 'held'
        bins[pos]['labels'].append('manual-count')
    else:
        bins[min(11, width-1)]['lot']['status'] = 'checked' if i % 2 else 'stocked'
    row = dict(format='stock-v2', capture=100_000+i, depot='D-04', bins=bins,
               audit=dict(row_count=len(bins), elapsed_ms=6000+i, verified=True))
    if style == 'early':
        row['format'] = 'stock-v3'
    if style == 'late':
        row['audit']['verified'] = 1
    return _wire(row)


def cases():
    """Generate complete local workloads. Values are entirely synthetic.

    A fresh validator sees each workload in list order. Replaying the same
    list with that validator measures a warm second pass. The distinct fresh
    inventory batch exceeds a 1 MiB whole-document cache. Early and late
    failures both use syntactically complete JSON.
    """
    def batch(name, schema, data, expected=True):
        return name, schema, data, [expected]*len(data)

    yield batch('telemetry-repeat', _telemetry_schema(), _repeat(_wire(_telemetry(2)), 128))
    yield batch('telemetry-varied', _telemetry_schema(), [_wire(_telemetry(i)) for i in range(128)])
    delivery = []
    for i in range(64):
        d = _delivery(i)
        if i % 3:
            d = dict(reversed(d.items()))
        delivery.append(_wire(d, escaped=bool(i % 2)))
    yield batch('delivery-varied', _delivery_schema(), delivery)
    yield batch('inventory-repeat', _inventory_schema(), _repeat(_inventory(), 64))
    # Four initial snapshots, then 15 groups of one new snapshot and three
    # replays of earlier ones. Byte-identical repeats use different buffers.
    hot = [_inventory(i) for i in range(4)]
    mixed = list(hot)
    for j in range(15):
        mixed.append(_inventory(j+4, style='fresh'))
        mixed.extend(memoryview(hot[(j+k) % 4]).tobytes() for k in range(3))
    yield batch('inventory-mixed', _inventory_schema(), mixed)
    for name, style, count in [
            ('inventory-fixed-edit', 'fixed', 64),
            ('inventory-moving-edit', 'moving', 64),
            ('inventory-fresh', 'fresh', 224),
            ('inventory-wrong-first', 'early', 32),
            ('inventory-wrong-last', 'late', 32)]:
        yield batch(name, _inventory_schema(), [_inventory(i, style=style) for i in range(count)],
                    style not in ('early', 'late'))


def sensors(sizes=(128,), *, count=64):
    """Integer telemetry from fixed-position instruments, one array per sample.

    At width 128 the two one-third probes lie near slots 43 and 86. The
    first, thirds and three cases change those slots separately and together.
    In shift, the first and last readings trade a decimal digit. Interior
    values stay fixed but move one byte on every successive sample.
    """
    if type(count) is not int or count < 1:
        raise ValueError('positive sample count required')
    for width in sizes:
        if type(width) is not int or width < 8:
            raise ValueError('eight or more instruments required')
        third = (width+2)//3
        stride = max(width, 1000)
        spread = tuple((2*j+1)*width//16 for j in range(8))
        for label, changed in [
                ('first', (0,)),
                ('thirds', (third, 2*third)),
                ('three', (0, third, 2*third)),
                ('scattered', spread),
                ('shift', ()),
                ('fresh', range(width))]:
            rows = []
            for t in range(count):
                values = list(range(100000, 100000+width))
                for i in changed:
                    values[i] += stride*t
                if label == 'shift':
                    low, high = 99000+t % 1000, 110000+t
                    values[0], values[-1] = (low, high) if t % 2 else (high, low)
                rows.append(_wire(values))
            if max(map(len, rows)) > 1 << 20:
                raise ValueError('sensor row exceeds 1 MiB')
            schema = dict(type='array', minItems=width, maxItems=width,
                          items=_count(max(999999, 110000+width+stride*count)))
            yield f'sensors-{width}-{label}', schema, rows, [True]*count


def windows(*, numeric_sizes=(128, 512), record_sizes=(24, 96), count=24):
    """Arrays of cumulative meter readings or nested measurements.

    Each input slides over one chronological series by 1, 4 or 12 items.
    The fresh control advances by the full width, sharing no whole items.
    Encoded nested readings include multibyte units and changing string sizes.
    """
    if type(count) is not int or count < 1:
        raise ValueError('positive sample count required')

    def measurement(i):
        return dict(tick=10000+i, sensor=f'zone-{i % 17}',
                    sample=dict(value=18+(i % 21)/4, unit='°C'), calibrated=bool(i % 5))

    for family, widths in [('meter', numeric_sizes), ('events', record_sizes)]:
        for width in widths:
            if type(width) is not int or width <= 12:
                raise ValueError('window must be wider than the largest shift')
            size = width*count
            if family == 'meter':
                items = [_wire(100000+i) for i in range(size)]
                item = _count(100000+size)
            else:
                items = [_wire(measurement(i)) for i in range(size)]
                sample = _record(value=dict(type='number', minimum=-50, maximum=100),
                                 unit=dict(type='string', const='°C'))
                item = _record(tick=_count(10000+size), sensor=_text(20), sample=sample,
                               calibrated=dict(type='boolean'))
            for shift in (1, 4, 12, width):
                name = f'shift{shift}' if shift != width else 'fresh'
                schema = dict(type='array', minItems=width, maxItems=width, items=item)
                rows = [b'['+b','.join(items[i:i+width])+b']'
                        for i in range(0, count*shift, shift)]
                if max(map(len, rows)) > 1 << 20:
                    raise ValueError('window exceeds 1 MiB')
                yield f'window-{family}-{width}-{name}', schema, rows, [True]*count


def scaling_cases(sizes=(4, 32, 256, 1024), *, count=8,
                  styles=('fixed', 'moving', 'fresh')):
    """Vary the bin count independently of cache and edit policy.

    Each scale uses the same record schema as inventory in cases(), increasing
    the count bounds only where needed. Select styles=('repeat',) to isolate
    byte-identical replay. Every document must fit the 1 MiB default profile.
    """
    if type(count) is not int or count < 1:
        raise ValueError('positive sample count required')
    styles = tuple(styles)
    if not set(styles) <= {'repeat', 'fixed', 'moving', 'fresh'}:
        raise ValueError('unknown inventory style')
    for width in sizes:
        if type(width) is not int or width < 1:
            raise ValueError('positive bin count required')
        for style in styles:
            if style == 'repeat':
                data = _repeat(_inventory(width=width), count)
            else:
                data = [_inventory(i, style=style, width=width) for i in range(count)]
            if max(map(len, data)) > 1 << 20:
                raise ValueError('inventory row exceeds 1 MiB')
            yield (f'scale-{width}-{style}', _inventory_schema(width),
                   data, [True]*len(data))


if __name__ == '__main__':
    print('case documents distinct bytes unique_bytes valid')
    for name, schema, payloads, expected in cases():
        for factory in (prepare_baseline, prepare_reusing_decoder):
            validator = factory(schema)
            if [validator(data) for data in payloads] != expected:
                raise SystemExit(f'{factory.__name__} disagreement for {name}')
        unique = set(payloads)
        print(name, len(payloads), len(unique), sum(map(len, payloads)), sum(map(len, unique)),
              sum(expected))
