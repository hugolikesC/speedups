"""Boundary tests for local JSON rows. Run with python3 -B test_prefix.py."""
from decimal import Decimal, localcontext
import json
import unittest

if __package__:
    from .prefix import PrefixGuard
else:
    from prefix import PrefixGuard


ROW = {
    'type': 'object',
    'properties': {
        'id': {'type': 'integer', 'minimum': 0, 'maximum': 9},
        'tags': {'type': 'array', 'items': {'type': 'string', 'enum': ['A', '𐀀']},
                 'minItems': 1, 'maxItems': 2},
        'ok': {'type': 'boolean', 'const': True},
        'note': {'type': 'null'}
    },
    'required': ['id', 'tags'],
    'additionalProperties': False
}
STRING = {'type': 'string'}
NUMBER = {'type': 'number'}
OBJECT = {'type': 'object'}
ARRAY = {'type': 'array'}


class PrefixTests(unittest.TestCase):
    def setUp(self):
        self.cases = 0

    def splits(self, schema, row, possible):
        """Try all two-piece splits, then one byte at a time."""
        for i in range(len(row)+1):
            guard = PrefixGuard(schema)
            first = guard.feed(row[:i])
            if possible:
                self.assertIs(first, True, (row, i))
            self.assertIs(guard.feed(b''), first)
            self.assertIs(guard.feed(row[i:]), possible, (row, i))
            if not possible:
                self.assertIs(guard.feed(b'null'), False)
        guard = PrefixGuard(schema)
        status = True
        for i in range(len(row)):
            old, status = status, guard.feed(row[i:i+1])
            if possible or not old:
                self.assertIs(status, possible, (row, i))
        self.assertIs(status, possible, row)
        self.cases += len(row) + 2

    def test_rows(self):
        for escaped in (True, False):
            row = json.dumps({'ok': True, 'tags': ['A', '𐀀'], 'id': 9.0, 'note': None},
                             ensure_ascii=escaped).encode()
            self.splits(ROW, row, True)
        self.splits(ROW, br'{"id":-0.0,"tags":["\uD800\uDC00"]}', True)
        self.splits(OBJECT, b' \r\t{"": [[], {}, false, null, -1.2E+3]}\n', True)
        self.splits(ARRAY, b'['*64+b']'*64, True)

    def test_schema_failures(self):
        for row in (b'{"id":0}', b'{"id":10,', b'{"id":-1 ', b'{"ID"',
                    b'{"id":true', b'{"ok":f', b'{"note":t', b'{"tags":[]',
                    b'{"tags":["B', b'{"tags":["A","A",', b'{"tags":[null',
                    br'{"id":1,"\u0069d"', b'{"tags":["A"],"id":0,"ok":false}'):
            self.splits(ROW, row, False)
        self.splits({'type': 'object', 'additionalProperties': False}, b'{"', False)
        self.splits({'type': 'array', 'maxItems': 0}, b'[0', False)
        self.splits({'type': 'array', 'minItems': 2}, b'[1]', False)
        self.splits({'type': 'boolean', 'enum': [1]}, b'true', False)
        self.splits({'type': 'number', 'const': False}, b'0 ', False)
        self.splits({'type': 'null', 'const': None}, b'null', True)

    def test_unicode(self):
        self.splits(STRING, br'"\b\f\n\r\t\/\\\"\u0000\uFFFF"', True)
        for value in ('z', 'λ', '汉', '🔭', '𐀀', '\U0010ffff', '\ufeff', '\0'):
            spec = {'type': 'string', 'minLength': 1, 'maxLength': 1, 'const': value}
            for escaped in (True, False):
                row = json.dumps(value, ensure_ascii=escaped).encode()
                self.splits(spec, row, True)
                self.splits(spec, row[:-1]+b'x', False)
        self.splits({'type': 'string', 'maxLength': 1}, '"é"'.encode(), False)
        self.splits({'type': 'string', 'minLength': 2}, '"🔭"'.encode(), False)
        self.splits({'type': 'string', 'enum': ['abc', 'abcde']}, b'"abcd"', False)
        mixed = '{"𐀀":0,'.encode() + br'"\ud800\udc00":1}'
        self.splits(OBJECT, mixed, False)

    def test_bad_encoding_or_escape(self):
        for row in (b'"\x80', b'"\xc0\xaf', b'"\xed\xa0\x80', b'"\xf4\x90\x80\x80',
                    b'"\xf0\x90\x80"', b'"\xf0\x90X', b'\xef\xbb\xbf"x"',
                    br'"\udc00', br'"\ud800"', br'"\ud800\u1234', br'"\ud800\n',
                    br'"\udfff', br'"\ud800\ud810', br'"\u12x', br'"\U1234', br'"\x'):
            self.splits(STRING, row, False)
        for char in range(32):
            self.splits(STRING, b'"'+bytes([char]), False)

    def test_numbers_are_provisional(self):
        spec = {'type': 'integer', 'minimum': 12, 'maximum': 12}
        guard = PrefixGuard(spec)
        for chunk in (b'1.', b'2', b'0e', b'+', b'1', b'\n'):
            self.assertIs(guard.feed(chunk), True)
        self.cases += 1
        self.splits(spec, b'1.2 ', False)
        self.splits(spec, b'120e-1 ', True)
        self.splits(spec, b'120.001e-1 ', False)
        self.splits({'type': 'integer'}, b'-0.000E-10000 ', True)
        self.splits({'type': 'integer'}, b'1.0E-10000 ', False)
        with localcontext() as ctx:
            ctx.prec = 2
            high = Decimal('100000000000000000.000001')
            spec = {'type': 'number', 'minimum': high, 'enum': [high]}
            self.splits(spec, b'100000000000000000.000001 ', True)
            self.splits(spec, b'100000000000000000.000002 ', False)
            self.splits(spec, b'100000000000000000 ', False)
        for row in (b'00', b'01', b'+3', b'--', b'-00', b'.3', b'1.+', b'1. ',
                    b'1.e', b'1e ', b'1E+-', b'0e1e', b'0x', b'NaN', b'Infinity',
                    b'-Infinity', b'12 3', b'1e1.', b'1.2.3', b'2_3'):
            self.splits(NUMBER, row, False)

    def test_incomplete_tokens(self):
        for schema, row in ((NUMBER, b'-'), (NUMBER, b'1e+'), (STRING, b'"\xf0\x90'),
                            (STRING, br'"\u123'), (STRING, br'"\ud800\udc'),
                            (ARRAY, b'[false,tru'), (OBJECT, b'{"a":nu'),
                            (ROW, b'{"id":1,'), (ROW, b'{"tags":["A","')):
            self.splits(schema, row, True)

    def test_profile_limits(self):
        self.splits(ARRAY, b'['*65, False)
        self.splits(OBJECT, b'{"x":'+b'['*64, False)
        self.splits(NUMBER, b'-'+b'9'*255+b' ', True)
        self.splits(NUMBER, b'-'+b'9'*256, False)
        self.splits(ARRAY, b'['+b'1'*257, False)
        self.splits(NUMBER, b'1E-'+b'0'*248+b'10000 ', True)
        self.splits(NUMBER, b'1E-'+b'0'*249+b'10000', False)
        self.splits(NUMBER, b'-1.0e+0010001', False)
        self.splits(OBJECT, b'{"x":1e-10001', False)

    def test_structure(self):
        for row in (b'{"a": [}', b'{"a": }', b'{1:2}', b'{"x"=0}', b'{}{}',
                    b'{"x":[false true', b'{"x":[null,]', b'{"a":0,}',
                    b'{"extra":{"a":true,"a"', b'{"x":fals ', b'{"a":[]x',
                    b'{"a":1e}', b'{]', b'{} \v', b'{}'+b'\xc2\xa0'):
            self.splits(OBJECT, row, False)
        self.splits(ARRAY, b'[{"a":1},{"a":2}]', True)
        for row in (b'[}', b'[,', b'[0,,', b'[0,]', b'[0 1', b'[nullx', b'[]]'):
            self.splits(ARRAY, row, False)

    def test_integer_runs(self):
        items = {'type': 'integer'}
        three = dict(ARRAY, items=items, minItems=3, maxItems=3)
        self.splits(three, b'[-0,\n1, -22]', True)
        self.splits(three, b'[1,2]', False)
        self.splits(three, b'[1,2,3,', False)
        self.splits(three, b'[1,2,]', False)
        self.splits(three, b'[1,2,3e-1]', False)
        self.splits(three, b'[1,2,3e+2]', True)
        self.splits(three, b'[1,2,33.3]', False)
        self.splits(three, b'[1,02,3]', False)
        self.splits(dict(three, items=STRING), b'[1,2,3]', False)
        self.splits(dict(three, items=dict(items, maximum=1)), b'[0,2,1]', False)
        self.splits(ARRAY, b'[1,2,{"a":[-1,-2,3]},true,0.1]', True)
        self.splits(ARRAY, b'[-'+b'9'*255+b',1,2]', True)
        self.splits(ARRAY, b'[-'+b'9'*256+b',1,2]', False)
        long_row = b'['+b'1,'*2200+b'0]'
        for width in (1, 3, 255, 256, 1024, len(long_row)):
            for limit in (2200, 2201):
                guard = PrefixGuard(dict(ARRAY, items=items, maxItems=limit))
                alive = all(guard.feed(long_row[i:i+width])
                            for i in range(0, len(long_row), width))
                self.assertIs(alive, limit == 2201)
                self.cases += 1

    def test_complete_fields(self):
        spec = {'type': 'object', 'properties': {
            'label': {'type': 'string', 'enum': ['a', 'ab', 'abc', 'abcd'],
                      'minLength': 2, 'maxLength': 3},
            'count': {'type': 'integer', 'const': 12}}}
        for n in range(1, 5):
            row = b'{"label":"'+b'a' + b'bcd'[:n-1]+b'","count":12}'
            self.splits(spec, row, n in (2, 3))
        self.splits(spec, br'{"label":"\u0061b","count":1.2E1}', True)
        self.splits(spec, br'{"label":"\u0061x"}', False)
        self.splits(spec, br'{"count":"12"}', False)
        self.splits(spec, br'{"count":false}', False)
        self.splits(spec, br'{"count":12,"count":12}', False)
        for length in (122, 123, 124, 128, 129):
            row = b'{"'+b'x'*length+b'":"ok"}'
            self.splits(spec, row, True)

    def test_horizon(self):
        # Every byte cutoff, including in a surrogate pair, UTF-8 sequence,
        # exponent, escaped key and malformed final token.
        for row in (br'{"i\u0064":1.2e0,"tags":["A"]}',
                    br'{"id":0e-9,"tags":["\ud800\udc00"]}!',
                    '{"id":4,"tags":["𐀀"]}'.encode(),
                    br'{"id":1,"id":2}', b'{"tags":["\xf0\x90X',
                    b'{"id":true,"tags":[]}'):
            for cutoff in range(len(row)+2):
                expected = PrefixGuard(ROW).feed(row[:cutoff])
                for width in (1, 3, len(row)):
                    probe = PrefixGuard(ROW, horizon=cutoff)
                    for i in range(0, len(row), width):
                        result = probe.feed(row[i:i+width])
                        self.assertIs(probe.exhausted,
                                      result and min(len(row), i+width) >= cutoff)
                    self.assertIs(result, expected, (row, cutoff, width))
                    if probe.exhausted:
                        self.assertIs(probe.feed(b'\xff'), True)
                    if not expected:
                        self.assertIs(probe.feed(b''), False)
                    self.cases += 1
        for value in (-1, 1.0, True):
            with self.assertRaises(ValueError):
                PrefixGuard(ROW, horizon=value)

    def test_long_local_string(self):
        guard = PrefixGuard({'type': 'string', 'maxLength': 65536})
        self.assertTrue(guard.feed(b'"'))
        for _ in range(256):
            self.assertTrue(guard.feed(b'x'*256))
        self.assertFalse(guard.feed(b'x'))
        self.cases += 1


def run():
    """Count streams checked, including each split position as a stream."""
    total = 0
    for name in unittest.defaultTestLoader.getTestCaseNames(PrefixTests):
        case = PrefixTests(name)
        case.debug()
        total += case.cases
    return total


def benchmark():
    """Local throughput observation with the chunks built before the timer."""
    from statistics import median
    from time import process_time_ns

    print('symbol bytes chunk_size median_cpu_ns_per_byte')
    for char in ('x', 'λ', '🔭'):
        for size in (2048, 8192, 32768):
            row = {'sample': char*(size//len(char.encode()))}
            data = json.dumps(row, ensure_ascii=False).encode()
            for width in (1, 128):
                chunks = tuple(data[i:i+width] for i in range(0, len(data), width))
                samples = []
                for _ in range(5):
                    guard = PrefixGuard(OBJECT)
                    start = process_time_ns()
                    ok = all(guard.feed(chunk) for chunk in chunks)
                    samples.append((process_time_ns()-start)/len(data))
                    if not ok:
                        raise AssertionError('valid stream rejected')
                print(char, len(data), width, round(median(samples), 1))


def horizon_benchmark():
    """Time the optional guard alone on one numeric array per local row."""
    from statistics import median
    from time import process_time_ns

    schema = {'type': 'object', 'properties': {
        'code': {'type': 'string', 'enum': ['AA', 'AB']},
        'values': {'type': 'array', 'items': {'type': 'integer'}}},
        'required': ['code', 'values'], 'additionalProperties': False}
    data = json.dumps({'code': 'AA', 'values': list(range(512))},
                      separators=(',', ':')).encode()
    width = 256
    chunks = tuple(data[i:i+width] for i in range(0, len(data), width))
    bad = [data.replace(b'"AA"', b'"AC"'), data.replace(b'"AA"', b'false'),
           data.replace(b'"code"', b'"name"')]
    class Scalar(PrefixGuard):
        _group_integers = False

    print('bytes chunk horizon early_rejects late_reject grouped_us scalar_us')
    for cap in (8, 16, 32, 64, 128, 256, None):
        early = sum(not PrefixGuard(schema, horizon=cap).feed(row) for row in bad)
        late = not PrefixGuard(schema, horizon=cap).feed(data[:-1]+b']')
        samples = {PrefixGuard: [], Scalar: []}
        for trial in range(7):
            for model in (samples if trial % 2 else reversed(samples)):
                start = process_time_ns()
                for _ in range(12):
                    guard = model(schema, horizon=cap)
                    for chunk in chunks:
                        if not guard.feed(chunk):
                            raise AssertionError('valid stream rejected')
                        if guard.exhausted:
                            break
                samples[model].append((process_time_ns()-start)/12000)
        print(len(data), width, cap, early, int(late),
              *(round(median(batch), 2) for batch in samples.values()))


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--horizon']:
        horizon_benchmark()
    elif sys.argv[1:] == ['--bench']:
        benchmark()
    else:
        print('Checked', run(), 'prefix streams')
