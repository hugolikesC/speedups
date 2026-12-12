"""Boundary, malformed-input and cache-isolation tests for local JSON rows.

Every curated case has a hand-specified result. Both the ordinary Python
decoder plus schema walk and the optimized validator must agree with it.
"""
import argparse
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING, ROUND_DOWN, localcontext
from itertools import chain

if __package__:
    from .differential import oracle, chunks, stream_check, _expect, DEFAULT_LIMIT
else:
    from differential import oracle, chunks, stream_check, _expect, DEFAULT_LIMIT


def fixtures():
    """Each row supplies a valid schema, byte limit, accepted and rejected data."""
    big = DEFAULT_LIMIT
    integer = {'type':'integer'}
    number = {'type':'number'}
    string = {'type':'string'}
    record = {'type':'object'}
    yield 'number grammar', number, big, [
        b'0', b'-0', b'0.1', b'1e0', b'3E+00', b'-1.2e-7', b'1e-10000',
        b'0e10000', b'1e10000', b'1e+00010000', b'9'*256, b'-'+b'1'*255,
        b'0.'+b'0'*253+b'9', b'1e'+b'0'*254,
    ], [
        b'', b' ', b'1 1', b'00', b'-01', b'+1', b'-', b'--0', b'.1', b'1.',
        b'1.e2', b'1e', b'1e+', b'1e-', b'01.00', b'-00.1', b'1E 2', b'0x10',
        b'1_000', b'NaN', b'Infinity', b'-Infinity', b'null', b'false', b'1\x00',
        '１'.encode(), b'1e10001', b'1e-10001', b'0e10001', b'1e00010001',
        b'9'*257, b'-'+b'1'*256, b'0.'+b'0'*254+b'9', b'1e'+b'0'*255,
    ]
    yield 'integrality', integer, big, [
        b'1.0', b'-0.0', b'0.300e1', b'-100e-2', b'1200.0e-2', b'1e10000',
        b'0e-10000', b'12345678901234567890123456789.000000000000000000000',
    ], [
        b'1e-10000', b'-1.001', b'12e-2', b'1.000000000000000000000000000001',
        b'0.9999999999999999999999999999999999', b'false', b'true', b'"0"',
    ]
    yield 'extendable number', dict(integer, minimum=12, maximum=12), big, [
        b'12', b'1.2e1', b'120e-1', b'0.012e+3', b' 12.000 \r\n',
    ], [b'1', b'1.2', b'120', b'11.99999999999999999999999', b'12.00000000000000001']
    yield 'decimal endpoints', dict(number, minimum=-0.1, maximum=0.1), big, [
        b'-0.10', b'0.1', b'10e-2', b'0.0999999999999999999999', b'-0',
    ], [b'-0.1000000000000000000001', b'0.1000000000000000000001', b'1e10000']
    yield 'large integer literal', dict(integer, const=9007199254740993), big, [
        b'9007199254740993', b'90071992547409930e-1', b'9007199254740993.00',
    ], [b'9007199254740992', b'9007199254740994', b'9007199254740993.00001']
    yield 'exact Decimal bounds', dict(number, minimum=Decimal('0.10000000001'),
            maximum=Decimal('0.10000000002')), big, [
        b'0.10000000001', b'0.100000000015', b'10000000002e-11',
    ], [b'0.1000000000200000000001', b'0.100000000009999999999', b'0.10']
    yield 'boolean is distinct', {'type':'boolean','enum':[0, True]}, big, [
        b'true', b'\ttrue\n',
    ], [b'false', b'0', b'1', b'True', b'tru', b'true false', b'truex']
    yield 'numeric enum', dict(number, enum=[True, 0, -2.5]), big, [
        b'0', b'-0.00', b'-2.50', b'-25e-1',
    ], [b'1', b'1.0', b'true', b'false', b'-2.50000000000000001']
    yield 'null', {'type':'null','const':None}, big, [
        b'null', b'\r\n\t null ',
    ], [b'nul', b'NULL', b'nullx', b'0', b'""', b'false', b'null null']
    yield 'unicode scalar count', dict(string, minLength=1, maxLength=1), big, [
        '"🦉"'.encode(), br'"\ud83e\udd89"', br'"\u0000"', br'"\uFFFF"',
        '"é"'.encode(), br'"\/"', br'"\\"', br'"\""', br'"\n"', '"\u2028"'.encode(),
    ], [b'""', '"e\u0301"'.encode(), br'"\ud83e\udd89x"', b'"aa"']
    yield 'exact string', dict(string, const='é'), big, [
        '"é"'.encode(), br'"\u00e9"', br'"\u00E9"',
    ], [br'"e\u0301"', b'"e"', b'"?"', br'"\\u00e9"']
    yield 'strings and utf8', string, big, [
        b'""', b'"a"', br'"\\uD800"', br'"\b\f\n\r\t\"\\\/"',
        br'"\ud800\udc00"', br'"\udbff\udfff"', b'"\xef\xbb\xbf"',
    ], [
        b'"', b'"abc', b'"\\', br'"\u0"', br'"\u000"', br'"\x20"', br'"\v"',
        br'"\U00000041"', br'"\uZZZZ"', br'"\ud800"', br'"\udFFF"',
        br'"\ud800\ud800"', br'"\udc00\ud800"', br'"\ud800x\udc00"',
        br'"\ud800\\udc00"', b'"\x00"', b'"\x1f"', b'"\n"', b'"\r"',
        b'"\xc0\xaf"', b'"\x80"', b'"\xe2\x82"', b'"\xed\xa0\x80"',
        b'"\xf4\x90\x80\x80"', b'"\xe0\x80\xaf"', b'"\xff"', b'"\xfe"',
        b'\xef\xbb\xbf"x"', b'\xff\xfe"\x00x\x00"\x00', b'\x00"\x00x\x00"',
        b'"x"\xc2\xa0', b'\x0b"x"', b'\x0c"x"', b'\x00"x"', b'"x"//comment',
    ]
    yield 'duplicate decoded keys', record, big, [
        b'{}', b'{"a":1,"A":2}', b'{"a":{"a":1}}', b'{"":0,"\\u0000":1}',
        br'{"e\u0301":1,"\u00e9":2}', br'{"a":1,"\\u0061":2}',
    ], [
        b'{"a":0,"a":1}', br'{"a":0,"\u0061":1}', br'{"/":0,"\/":1}',
        '{"🦉":0,"\\ud83e\\udd89":1}'.encode(), b'{"a":{"x":0,"x":1}}',
        br'{"\ud800":0}', br'{"extra":"\udc00"}', br'{"extra":[{"\udfff":0}]}',
        b'{"extra":[NaN]}', b'{"extra":-Infinity}', b'{"extra":0e10001}',
        b'{"extra":'+b'7'*257+b'}', b'{"x":1,}', b'{"x":}', b'{x:1}',
        b'{"x" 1}', b'{"x":1 "x":2}', b'{"x":01}', b'{,}', b'{}{}',
    ]
    fixed = dict(record, properties={
        'x':dict(integer, minimum=1, maximum=3),
        'rows':{'type':'array','items':dict(string, enum=['q','🦉']), 'minItems':1, 'maxItems':2},
        'y':{'type':'boolean'}}, required=['x','rows'], additionalProperties=False)
    yield 'required nested fields', fixed, big, [
        b'{"rows":["q"],"x":1.0}',
        br'{"\u0078":3,"r\u006fws":["\ud83e\udd89","q"],"y":false}',
    ], [
        b'{}', b'{"x":1}', b'{"rows":["q"]}', b'{"x":true,"rows":["q"]}',
        b'{"x":0,"rows":["q"]}', b'{"x":4,"rows":["q"]}', b'{"x":1,"rows":[]}',
        b'{"x":1,"rows":[1]}', b'{"x":1,"rows":["q","q","q"]}',
        b'{"x":1,"rows":["q"],"y":0}', b'{"x":1,"rows":["q"],"z":false}',
    ]
    array = {'type':'array','items':integer,'minItems':1,'maxItems':2}
    yield 'array separators', array, big, [
        b'[0]', b'[1,-0.0]', b' \n[ 1e2, 2 \t]\r',
    ], [
        b'[]', b'[1,]', b'[1 2]', b'[1,,2]', b'[,1]', b'[1,2,3]', b'[false]',
        b'[null]', b'[[1]]', b'[1', b'[0.1]', b'[1]x', b'[1,/*x*/2]',
    ]
    yield 'raw byte cap', string, 6, [
        b'"abcd"', '"🦉"'.encode(), b'  ""  ',
    ], [b'"abcde"', ' "🦉"'.encode(), b'  ""   ', br'"\u0061"']
    yield 'container depth', record, big, [
        b'{"x":'+b'['*63+b'0'+b']'*63+b'}',
        b'{"x":'*64+b'0'+b'}'*64,
    ], [
        b'{"x":'+b'['*64+b'0'+b']'*64+b'}',
        b'{"x":'*65+b'0'+b'}'*65,
        b'{"x":'+b'['*1100+b'0'+b']'*1100+b'}',
    ]


def _direct(validator, data, expected, label):
    _expect(validator.validate(data), expected, label)
    _expect(validator.validate(bytes(bytearray(data))), expected, label+' repeated')
    return 2


def _collisions(validator_class):
    """Use identical data in unlike validators and alternate close byte strings."""
    docs = [b'1', b'1.0', b'0', b'true', b'1e0', b'1e1', b'1 ', b'10', b'1\x00']
    schemas = [{'type':'integer','const':1}, {'type':'integer','minimum':10},
               {'type':'boolean'}, {'type':'number','maximum':0}]
    validators = [validator_class(deepcopy(s),cache_bytes=64,max_entries=1) for s in schemas]
    count = 0
    for doc in chain(docs, reversed(docs)):
        for validator, s in zip(validators, schemas):
            expected = oracle(s, doc)
            count += _direct(validator, doc, expected, 'schema cache isolation')
    return count


def _raises(error, test, label):
    try:
        test()
    except error:
        return 1
    raise AssertionError(f'{label} expected {error.__name__}')


def _lifecycle(validator_class):
    """Check byte discipline and both absorbing states of a finished stream."""
    v = validator_class({'type':'integer'})
    count = 0
    for wrong in ('0', bytearray(b'0'), memoryview(b'0'), 0, None):
        count += _raises(TypeError, lambda: v.validate(wrong), 'nonbytes validate')
        count += _raises(TypeError, lambda: v.stream().feed(wrong), 'nonbytes feed')
    for early in (False, True):
        for data, verdict in ((b'42',True), (b'1e',False), (b'nil',False)):
            stream = v.stream(early=early)
            stream.feed(data)
            for _ in range(2):
                _expect(stream.finish(), verdict, 'idempotent finish')
                count += 1
            count += _raises(RuntimeError, lambda: stream.feed(b''), 'feed after finish')
    return count


def _schemas(validator_class):
    bad = [None, [], {}, {'type':[]}, {'type':'unknown'},
           {'type':'number','minItems':0}, {'type':'object','optional':True},
           {'type':'null','maximum':1}, {'type':'integer','minimum':False},
           {'type':'boolean','enum':[]}, {'type':'string','enum':'abc'},
           {'type':'string','const':[]}, {'type':'object','enum':[{}]},
           {'type':'array','items':False}, {'type':'array','maxItems':-1},
           {'type':'string','minLength':True}, {'type':'array','maxItems':2.5},
           {'type':'object','properties':[]}, {'type':'object','properties':{'x':{}}},
           {'type':'object','required':['x','x']}, {'type':'object','required':[None]},
           {'type':'object','additionalProperties':1},
           {'type':'number','minimum':float('nan')}, {'type':'number','const':float('inf')},
           {'type':'number','enum':[Decimal('NaN')]}]
    return sum(_raises(ValueError, lambda: validator_class(spec), 'invalid schema')
               for spec in bad)


def _layout_changes(validator_class):
    """Train on fixed field order, then vary boundaries inside each scalar slot."""
    row = {'type':'object', 'required':['n','label','xs','flag'],
           'additionalProperties':False,
           'properties':{'n':{'type':'integer','minimum':0,'maximum':9999},
                         'label':{'type':'string'},
                         'xs':{'type':'array','items':{'type':'integer'},
                               'minItems':2,'maxItems':2},
                         'flag':{'type':'boolean'}}}
    seed = b'{"n":1,"label":"q","xs":[1,2],"flag":true}'
    # Include a literal delimiter inside an escaped string, malformed layout
    # changes, valid reordered fields, extra properties and duplicate keys.
    probes = [
        (b'1,"extra":2',False), (b'1,"n":2',False),
        (b'1,"\\u006E":2',False), (b'1,"xs":[3,4]',False),
        (b'1,"label":"q"',False), (b'1.5',False), (b'true',False),
        (b'1} {"n":2',False), (b'[1,2]',False), (b'1e-1',False),
        (b'10.0',True), (b'1e+2',True), (b'10000',False),
    ]
    changed = [(seed.replace(b':1,',b':'+x+b',',1), result) for x,result in probes]
    changed.extend([
        (seed.replace(b'"q"',b'"q","extra":2'),False),
        (seed.replace(b'"q"',b'"q","label":"q"'),False),
        (seed.replace(b'"q"',b'"q,\\\"extra\\\":2"'),True),
        (seed.replace(b'"q"',b'"q\\u0022,\\u0022flag\\u0022:true"'),True),
        (seed.replace(b'[1,2]',b'[1,2,3]'),False),
        (seed.replace(b'[1,2]',b'[1,2],"extra":[1,2]'),False),
        (seed.replace(b'[1,2]',b'[0,1.0]'),True),
        (seed.replace(b'true',b'false,"extra":2'),False),
        (seed.replace(b'true',b'false'),True),
        (b'{"xs":[3,4],"label":"q","n":1,"flag":true}',True),
        (b'{"n":2,"label":"q","xs":[1,2],"flag":true} []',False),
    ])
    # The common leading field forces layout eligibility. Retain a single
    # exact entry, alternating each probe with a different valid row. That
    # forces the first validation of every probe through the layout path.
    row['properties']['pad'] = {'type':'string'}
    prefix = b'{"pad":"'+b'p'*820+b'",'
    changed = [(prefix+data[1:], expected) for data,expected in changed]
    seed = prefix+seed[1:]
    count = 0
    for layout in (True,False):
        v = validator_class(deepcopy(row),use_layout=layout,cache_bytes=2048,max_entries=1)
        for i in range(101,105):
            data = seed.replace(b':1,',b':'+str(i).encode()+b',',1)
            _expect(v.validate(data), True, 'layout warmup')
            count += 1
        _expect(v.info()['layout_hits'] > 0, layout, 'observed layout learning')
        for i,(data, expected) in enumerate(changed):
            label = f'layout change {data[-100:]!r}'
            _expect(oracle(row,data),expected,label+' oracle')
            before = v.info()
            count += _direct(v,data,expected,label)
            after = v.info()
            if layout:
                tried = ((after['layout_hits']-before['layout_hits'])+
                         (after['layout_misses']-before['layout_misses']))
                _expect(tried == 1, True, 'probe bypassed layout')
            count += stream_check(v, chunks(data,[3,1,2]), expected, True, label)
            fresh = seed.replace(b':1,',b':'+str(i+201).encode()+b',',1)
            _expect(v.validate(fresh), True, 'layout recovery')
            if layout:
                _expect(v.info()['layout_hits'] > after['layout_hits'], True, 'lost layout')
            count += 1
    return count


def _nested_layout(validator_class):
    """Force descent into an unconstrained object with a changed deep slot."""
    v = validator_class({'type':'object'}, max_entries=1)
    prefix = b'{"outer":{"pad":"'+'é'.encode()*460+b'","x":'
    count = 0
    for value, result in [(b'1',True), (b'2',True), (b'20e2',True),
                          (b'['*62+b'0'+b']'*62,True),
                          (b'['*63+b'0'+b']'*63,False)]:
        data = prefix+value+b'}}'
        _expect(oracle({'type':'object'},data),result,'nested oracle')
        _expect(v.validate(data),result,'nested layout')
        count += 1
    _expect(v.info()['layout_hits'] >= 2,True,'nested layout was not active')
    _expect(v.info()['layout_misses'] >= 1,True,'deep slot escaped retry')
    return count


def _cache_limits(validator_class):
    """Exercise entry and byte limits independently and check explicit clear."""
    changes = [(b'""', True), (b'"x"',True), (b'"ab"',True), (b'""',True),
               (b'"a"',True), (b'0',False), (b'0',False), (b'"123456789"',True),
               (b'"1234567890"',True), (b'"12345678901"',False)]
    count = 0
    for entries, budget in [(3,10), (9,7), (0,10), (2,0)]:
        v = validator_class({'type':'string'},cache_bytes=budget,max_entries=entries,
                            max_bytes=12)
        for data, expected in changes:
            _expect(v.validate(data),expected,'bounded cache')
            stats = v.info()
            _expect(stats['entries'] <= entries and stats['payload_bytes'] <= budget,
                    True, 'retained too much')
            count += 1
        if entries and budget:
            _expect(stats['evictions'] > 0 and stats['hits'] > 0, True, 'cache not exercised')
        v.clear()
        _expect(all(n == 0 for n in v.info().values()), True, 'clear left counters or data')
    return count


def run(validator_class=None):
    if validator_class is None:
        if __package__:
            from .engine import Validator as validator_class
        else:
            from engine import Validator as validator_class
    count = 0
    for title, schema, limit, good, bad in fixtures():
        fast = validator_class(deepcopy(schema),max_bytes=limit)
        streamed = validator_class(deepcopy(schema),max_bytes=limit,cache_bytes=64,max_entries=2)
        for expected, items in [(True,good),(False,bad)]:
            for i, data in enumerate(items):
                label = f'{title} #{i} {data[:60]!r}'
                _expect(oracle(schema, data, max_bytes=limit), expected, label+' oracle')
                count += _direct(fast, data, expected, label)
                for early in [True, False]:
                    count += stream_check(streamed, chunks(data,[1]), expected, early, label)
                # Probe all short two-way cuts, including empty fragments.
                if len(data) <= 48:
                    for cut in range(len(data)+1):
                        count += stream_check(streamed, [data[:cut], data[cut:]],
                                              expected, True, f'{label} cut {cut}')
    with localcontext() as context:
        context.prec = 2
        count += _layout_changes(validator_class)
    count += _nested_layout(validator_class)+_cache_limits(validator_class)
    return count+_collisions(validator_class)+_schemas(validator_class)+_lifecycle(validator_class)


def _edits(validator_class):
    """Insert, delete or replace one span at every byte boundary of a row tail."""
    schema = {'type':'object','properties':{
        'pad':{'type':'string'}, 'i':{'type':'integer'}, 'n':{'type':'integer'},
        'tag':{'type':'string'}, 'xs':{'type':'array', 'items':{'type':'integer'},
                                        'minItems':2,'maxItems':2},
        'ok':{'type':'boolean'}},
        'required':['pad','i','n','tag','xs','ok'], 'additionalProperties':False}
    prefix = b'{"pad":"'+b'p'*792+b'","i":'
    suffix = '10,"tag":"é\\",:","xs":[1,2],"ok":true}'.encode()
    options = [b'', b'0', b'9', b'e', b'.', b' ', b',', b':', b'"', b'\\',
               b'}', b']', b'\x00', b'\xff', b'true', b',"extra":0', b',"n":1']
    edits = {suffix[:i]+sub+suffix[i+skip:] for i in range(len(suffix)+1)
             for sub in options for skip in (0,1)}
    edits.discard(suffix)
    v = validator_class(schema, max_entries=1, cache_bytes=4096)
    stats = dict(probes=0, accepted=0, hits=0, retries=0, other=0)

    def reset(serial):
        row = prefix+str(serial).encode()+b',"n":'+suffix
        _expect(v.validate(row),True,'recovery row')

    for k in range(1,7):
        reset(k)
    for k, tail in enumerate(sorted(edits), start=7):
        row = prefix+b'0,"n":'+tail
        expected = oracle(schema,row)
        before = v.info()
        _expect(v.validate(row),expected,f'edit {tail!r}')
        after = v.info()
        stats['probes'] += 1
        stats['accepted'] += expected
        if after['layout_hits'] > before['layout_hits']:
            stats['hits'] += 1
        elif after['layout_misses'] > before['layout_misses']:
            stats['retries'] += 1
        else:
            stats['other'] += 1
        reset(k)
    _expect(stats['hits'] > 0 and stats['retries'] > 0, True, 'edits skipped the layout')
    return stats


def _slot_changes(validator_class):
    """Change a few of 96 numeric slots, then perturb a previously fixed area."""
    schema = {'type':'array','minItems':96,'maxItems':96,'items':
              {'type':'integer','minimum':0,'maximum':99_999_999}}
    parts = [str(70_000_000+i).encode() for i in range(96)]

    def encode(values):
        return b'['+b','.join(values)+b']'

    report = []
    for first in ([(13,),(21,43),(43,76)], [(13,43)]*3):
        v = validator_class(schema, max_entries=1, cache_bytes=4096)
        seen = 0

        def test(values, expected, title):
            nonlocal seen
            doc = encode(values)
            _expect(oracle(schema,doc),expected,title+' oracle')
            _expect(v.validate(doc),expected,title)
            seen += 1

        seed = parts[:]
        seed[-1] = b'80000001'
        test(seed,True,'initial sample')
        test(parts,True,'second sample')
        changes = first+[(13,43)]*5
        for k, indices in enumerate(changes):
            row = parts[:]
            for i in indices:
                row[i] = str(80_000_000+k).encode()
            test(row,True,f'rotating slot set {indices}')
        _expect(v.info()['compact_hits'] >= 3, True, 'slot specialization did not activate')

        # Re-establish a stable pair between probes. A formerly constant
        # field can change, and a variable slot can gain a sibling.
        for i, (at, value, valid) in enumerate([
                (0,b'true',False), (95,b'1,2',False), (43,b'1.5',False),
                (12,b'-100',False), (14,b'100000000',False), (55,b'1',True),
                (12,b'0.2e1',True), (75,b'1,2',False)]):
            for j in range(4):
                row = parts[:]
                row[13] = str(81_000_000+4*i+j).encode()
                row[43] = b'82000000'
                test(row,True,'stable slot update')
            row[at] = value
            test(row,valid,'changed slot or sibling')
        _expect(v.info()['compact_hits'] >= 30, True, 'lost slot specialization')

        # Consecutive misses in the specialized plan should still agree
        # with full decoding via the ordinary layout or a complete retry.
        for indices in [(0,), (1,95), (76,88), (12,13,14), (13,43)]:
            row = parts[:]
            for i in indices:
                row[i] = b'1234'
            test(row, True, 'changing previously stable positions')

        for width in (12,13,96):
            row = parts[:]
            row[:width] = [b'3']*width
            test(row,True,'many changed slots')
            row[-1] = b'false'
            test(row,False,'invalid last slot after many changes')
            test(parts,True,'recovery after many changes')
        info = v.info()
        report.append(dict(probes=seen, hits=info['layout_hits'], compact=info['compact_hits'],
                           retries=info['layout_misses']))
    return report


def _contexts(validator_class):
    """Extreme caller rounding and exponent settings must not round JSON values."""
    total = 0
    for traps, mode in ((True,ROUND_CEILING),(False,ROUND_DOWN)):
        with localcontext() as ctx:
            ctx.prec,ctx.Emax,ctx.Emin,ctx.clamp,ctx.rounding = 1,2,-2,1,mode
            for signal in ctx.traps:
                ctx.traps[signal] = traps
            for title,spec,limit,good,bad in fixtures():
                if spec['type'] not in ('number','integer'):
                    continue
                v = validator_class(spec,max_bytes=limit)
                for expected,rows in [(True,good),(False,bad)]:
                    for row in rows:
                        _expect(oracle(spec,row),expected,title+' context oracle')
                        _expect(v.validate(row),expected,title+' context validator')
                        total += 1+stream_check(v,chunks(row,[2,5]),expected,True,title)
    return total


def _containers(validator_class):
    """A selected child may itself contain punctuation and arbitrarily many members."""
    child = {'type':'object','additionalProperties':False,'required':['s','a'],
             'properties':{'s':{'type':'string'},'a':{'type':'array','minItems':1,
                             'maxItems':3,'items':{'type':'integer'}}}}
    parent = {'type':'object','additionalProperties':False,'required':['pad','v','k'],
              'properties':{'pad':{'type':'string'},'v':child,'k':{'type':'null'}}}
    original = b'{"s":"q","a":[1,2]}'
    large = b'{"s":"'+b'q'*420+b'","a":[1,2]}'
    loose = {'type':'object'}
    bounded = {'type':'array','minItems':3,'maxItems':3}
    substitutions = [
        (br'{"\u0061":[0],"s":"q"}',True),
        (br'{"a":[1,2,3],"s":"x},\"k\":null"}',True),
        (b'{"a":[0.2e1],"s":""}',True),
        (b'{"a":[],"s":"q"}',False),
        (b'{"a":[1,2,3,4],"s":"q"}',False),
        (b'{"a":[1,true],"s":"q"}',False),
        (b'{"a":[1],"b":"q"}',False),
        (br'{"a":[1],"s":"q","\u0073":"q"}',False),
        (br'{"a":[1],"s":"\ud800"}',False),
        (original+b',"k":null',False),
        (original+b',"extra":1',False),
        (original+b'[]',False), (b'null',False),
    ]
    replacements = [
        (b'null',True), (b'1.25e-1',True), (b'{}',True),
        (b'{"x":[null,"}"],"u":3}',True),
        (b'[[true],false,[[],{}]]',True),
        (b'['*63+b'0'+b']'*63,True), (b'['*64+b'0'+b']'*64,False),
        (br'{"x":"ok","\u0078":2}',False), (br'{"u":"\ud800"}',False),
        (br'{"u":"\ud800\ud800\udc00"}',False),
        (b'[0e-10001]',False), (b'[1e10000]',True), (b'[1e+]',False),
        (b'['+b'9'*257+b']',False), (b'false0',False),
        (b'1e',False), (b'1e+',False), (b'1.',False), (b'1-0',False),
        (b'\xef\xbb\xbf1',False),
    ]
    variants = [
        (parent,original,substitutions),
        (parent,large,substitutions+[(large.replace(b'[1,2]',b'[3]'),True),
                                    (large.replace(b'[1,2]',b'[null]'),False)]),
        (loose,b'1',replacements+[(b'1,"extra":2',True),(b'1,"k":3',False)]),
        (bounded,b'1',replacements+[(b'1,2',False),(b'1], [2',False)]),
        # A padded empty container can be left entirely in the fixed slices.
        (loose,b'{'+b' '*420+b'}',[(b'[]',True),(b'{"new":0}',True),(b'{1}',False)]),
    ]
    stats = dict(probes=0,hits=0,retries=0,valid_retries=0)
    for spec, old, probes in variants:
        def wrap(part, serial=0):
            pad = b'"'+b'p'*810+str(serial).encode()+b'"'
            if spec['type'] == 'array':
                return b'['+pad+b','+part+b',null]'
            return b'{"pad":'+pad+b',"v":'+part+b',"k":null}'

        v = validator_class(spec,max_entries=1,cache_bytes=4096)
        for k in (1,0,2):
            _expect(v.validate(wrap(old,k)),True,'container warmup')
        _expect(v.info()['layout_hits'] > 0,True,'container layout absent')
        for k,(part, expected) in enumerate(probes, start=3):
            data = wrap(part)
            label = f'container {part[:42]!r}'
            _expect(oracle(spec, data),expected,label+' oracle')
            before = v.info()
            _expect(v.validate(data),expected,label)
            after = v.info()
            hit = after['layout_hits'] > before['layout_hits']
            retry = after['layout_misses'] > before['layout_misses']
            _expect(hit != retry, True, label+' layout attempt')
            stats['probes'] += 1
            stats['hits'] += hit
            stats['retries'] += retry
            stats['valid_retries'] += retry and expected
            _expect(v.validate(wrap(old,k)),True,'container recovery')
    _expect(stats['valid_retries'] > 0,True,'no valid shape changes')
    return stats


def _windows(validator_class):
    """Retain complete old suffixes while changing counts, boundaries and new rows."""
    stats = dict(probes=0, shifts=0, valid_fallbacks=0, rejected=0)

    def numbers(i):
        return str(-7_000_000_000-i).encode()

    def strings(i):
        # More than 48 common bytes. A probe alone cannot identify the shift.
        return b'"'+b'p'*61+b','+'é'.encode()+str(i).encode()+b'"'

    def records(i):
        return b'{"tag":'+strings(i)+b',"n":'+str(i).encode()+b'}'

    integer = {'type':'integer','minimum':-9_999_999_999,'maximum':9_999_999_999}
    string = {'type':'string','minLength':1,'maxLength':80}
    obj = {'type':'object','properties':{'n':integer,'tag':string},
           'required':['tag','n'],'additionalProperties':False}

    def row(values):
        return b'['+b','.join(values)+b']'

    def learn(spec, tokens, n):
        v = validator_class(spec,cache_bytes=32768,max_entries=1)
        for start in range(3):
            _expect(v.validate(row(tokens[start:start+n])), True, 'array training')
        _expect(v.info()['window_hits'] > 0, True, 'window failed to engage')
        return v

    def check(v, spec, data, wanted, require_hit=False):
        label = f'window tail {data[-72:]!r}'
        _expect(oracle(spec,data),wanted,label+' oracle')
        before = v.info()['window_hits']
        _expect(v.validate(data),wanted,label)
        hit = v.info()['window_hits'] > before
        if require_hit:
            _expect(hit,True,label+' did not use retained suffix')
        stats['probes'] += 1
        stats['shifts'] += hit
        stats['valid_fallbacks'] += wanted and not hit
        stats['rejected'] += not wanted

    groups = [
        (88, numbers, integer, [
            (b'-0',True), (b'0.4e1',True), (b'-100.000',True),
            (b'-10000000000',False), (b'1e+',False), (b'01',False),
            (b'-12.25',False), (b'1,2',False), (b'false',False)]),
        (16, strings, string, [
            (br'"\ud83e\udd89"',True), ('"🦉"'.encode(),True),
            (br'"x],\"y\",["',True), (br'"\ud83e"',False), (b'"a","b"',False),
            (b'""',False), (b'"'+b'a'*81+b'"',False)]),
        (20, records, obj, [
            (br'{"\u006e":-1,"tag":"a,b]"}',True),
            (br'{"tag":"x","n":0,"\u006e":1}',False),
            (br'{"tag":"a","n":2,"extra":3}',False),
            (br'{"tag":"a","n":true}',False),
            (records(1)+b','+records(2),False)]),
        (20, strings, None, [
            (b'null',True), (b'['*63+b'0'+b']'*63,True),
            (b'['*64+b'0'+b']'*64,False), (b'{"z":0,"z":1}',False),
            (b'[1e10001]',False), (br'["\ud800"]',False)])
    ]
    for n, token, item, additions in groups:
        spec = dict(type='array',minItems=n,maxItems=n)
        if item:
            spec['items'] = item
        tokens = [token(i) for i in range(n+20)]
        retained = tokens[3:n+2]
        extra = tokens[n+2]
        stem = b'['+b','.join(retained)
        valid = stem+b','+extra+b']'
        changed = [(stem+b','+value+b']',result,result) for value,result in additions]
        changed += [
            (stem+b']',False,False), (stem+extra+b']',False,False),
            (stem+b',,'+extra+b']',False,False), (stem+b';'+extra+b']',False,False),
            (stem+b',1,'+extra+b']',False,False), (stem+b','+extra,False,False),
            (valid+b' []',False,False), (valid+b'\x00',False,False),
            (valid[:-1]+b',]',False,False), (valid[:-1]+b'}',False,False),
            (b'\t [\r\n'+stem[1:]+b' \t, \n'+extra+b' \r]\t',True,True),
            (valid.replace(b',',b', ',1),True,False),
            (row(retained[:4]+[b'1e+']+retained[5:]+[extra]),False,False),
        ]
        for data,expected,fast in changed:
            v = learn(spec,tokens,n)
            check(v,spec,data,expected,fast)
            if not expected:
                # A failed probe must not commit its tentative positions.
                check(v,spec,valid,True,True)

        # A changed count can be legal under a different root schema.
        loose = dict(type='array')
        for data in (stem+b']', stem+b',null,'+extra+b']'):
            check(learn(loose,tokens,n),loose,data,True)

    # Change both the amount dropped and the length of new tokens. The
    # translated indices must continue to work after all old values expire.
    n = 88
    tokens = [numbers(i) for i in range(n+2)]
    spec = dict(type='array',minItems=n,maxItems=n,items=integer)
    v = learn(spec,tokens,n)
    values = tokens[2:]
    for j,k in enumerate((1,16,8,2,15,9,7,13,4,6,10,14,3,5,8,1,12,11)):
        append = [str(j*100+i).encode()+[b'',b'.0',b'0e-1'][i%3] for i in range(k)]
        values = values[k:]+append
        # Leading whitespace can make the translated base negative.
        data = b' '*(64 if j==0 else j%7)+row(values)+b'\n'
        if k > 1:
            check(v,spec,row(values[:-1]+[b'1e+']),False)
        check(v,spec,data,True,True)
    return stats


def _broad(validator_class):
    """Probe the recursive seed scanner at 31, 32 and 33 object members."""
    exact = [Decimal('1e10000'),Decimal('1e-10000'),Decimal('9007199254740993.0')]
    fields = {k:dict(type='number',const=c) for k,c in zip('ABC',exact)}
    fields['id'] = {'type':'integer'}
    token = br'{"\u0041":1e10000,"B":1e-10000,"C":9007199254740993.0,'
    checks = 0
    for width in (31,32,33):
        filler = b''.join(b'"x'+str(i).encode()+b'":0,' for i in range(width-4))
        items = [token+filler+b'"id":'+str(i).encode()+b'}' for i in range(20)]
        spec = dict(type='array',items=dict(type='object',properties=fields,
                    required=list(fields)),minItems=16,maxItems=16)
        v = validator_class(spec,max_entries=1,cache_bytes=65536)

        def test(parts, expected):
            data = b'['+b','.join(parts)+b']'
            _expect(oracle(spec,data),expected,'broad seed oracle')
            _expect(v.validate(data),expected,'broad seed window')

        for start in range(3):
            test(items[start:start+16],True)
            checks += 1
        _expect(v.info()['window_hits'] > 0,True,'nested window absent')
        for source, target in [(b'1e10000',b'1e9999'),(b'1e-10000',b'0.0'),
                               (b'0993.0',b'0992.0'),(b'"id"',b'"A":0,"id"')]:
            test(items[3:18]+[items[18].replace(source,target)],False)
            # Restore the same valid window reference before the next probe.
            test(items[1:17],True)
            checks += 2
        test(items[3:19],True)
        checks += 1
    return checks


def sweep(validator_class=None):
    """Optional wider local check of layout reuse and Decimal context isolation."""
    if validator_class is None:
        if __package__:
            from .engine import Validator as validator_class
        else:
            from engine import Validator as validator_class
    return dict(edits=_edits(validator_class), slot_changes=_slot_changes(validator_class),
                context_verdicts=_contexts(validator_class), containers=_containers(validator_class),
                windows=_windows(validator_class), broad=_broad(validator_class))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sweep', action='store_true', help='also test layout variations')
    options = parser.parse_args()
    print('adversarial verdicts', run())
    if options.sweep:
        print('layout variations', sweep())
