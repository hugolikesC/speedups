"""Draft application-level checks. No timing or engine implementation."""
from collections import Counter
import gc
from hashlib import sha256
from random import Random
import re
import sys
import weakref


def check(ok,why):
    if not ok:
        raise AssertionError(why)


def leaves(value,depth=0):
    t = type(value)
    if t is tuple:
        check(depth<4, 'summary nesting')
        return sum(leaves(item,depth+1) for item in value)
    if t is bytes:
        check(len(value)<=128, 'summary bytes')
    elif t is int:
        check(value.bit_length()<=128, 'summary integer')
    else:
        check(t is bool or value is None, 'summary type')
    return 1


def frozen(value):
    check(leaves(value)<=64, 'summary leaves')
    # Canonical repr is type-sensitive on this exact closed domain, even
    # inside nested tuples with e.g. True versus the integer 1.
    return ascii(value).encode('ascii')


def check_parts(scan,merge,data,i,j):
    empty = scan(b'')
    whole = frozen(scan(data))
    a,b,c = scan(data[:i]),scan(data[i:j]),scan(data[j:])
    for part in (empty,a,b,c):
        expected = frozen(part)
        check(frozen(merge(empty,part))==expected, 'left identity')
        check(frozen(merge(part,empty))==expected, 'right identity')
    ab,bc = merge(a,b),merge(b,c)
    check(frozen(ab)==frozen(scan(data[:j])), 'prefix homomorphism')
    check(frozen(bc)==frozen(scan(data[i:])), 'suffix homomorphism')
    check(frozen(merge(ab,c))==whole, 'left group')
    check(frozen(merge(a,bc))==whole, 'right group')


def put(digest, blob):
    digest.update(len(blob).to_bytes(8,'big'))
    digest.update(blob)


def sample(cases,seed):
    group = cases(seed)
    check(type(group) is dict and len(group)==1, 'case dictionary')
    (label,case), = group.items()
    check(type(label) is str and re.fullmatch('[a-z]+(?:-[a-z]+){1,2}',label), 'case label')
    check(type(case) is tuple and len(case)==4, 'sample tuple')
    doc,scan,merge,edits = case
    check(type(doc) is bytes and callable(scan) and callable(merge), 'initial or callables')
    check(type(edits) is list and 48<=len(edits)<=128, 'edit count')
    return label,case


def oracle(case):
    doc,scan,_,edits = case
    counts = Counter(initial=len(doc), total=len(doc), maximum=len(doc))
    source,answers = sha256(),sha256()
    put(source,doc)
    expected = [frozen(scan(doc))]
    for change in edits:
        check(type(change) is tuple and len(change)==3, 'edit tuple')
        a,b,data = change
        check(type(a) is type(b) is int and 0<=a<=b<=len(doc), 'indices')
        check(type(data) is bytes and len(data)<=524288, 'new bytes')
        put(source,a.to_bytes(8,'big')+b.to_bytes(8,'big')+data)
        kind = ('replace' if data else 'delete') if a<b else ('insert' if data else 'empty')
        counts[kind] += 1
        counts['resized'] += len(data)!=b-a
        doc = doc[:a]+data+doc[b:]
        counts['maximum'] = max(counts['maximum'],len(doc))
        counts['total'] += len(doc)
        expected.append(frozen(scan(doc)))
    check(counts['maximum']<=524288 and 1000000<=counts['total']<=20000000, 'length limits')
    check(all(counts[k] for k in ('insert','delete','replace')), 'missing edit kind')
    for x in expected:
        put(answers,x)
    counts.update(final=len(doc),edits=len(edits))
    return (dict(counts),source.hexdigest(),answers.hexdigest()),expected


class Client:
    def __init__(self,special,doc,scan,merge):
        self.obj = special(bytes(bytearray(doc)),scan,merge)
        self.document = doc
        self.scan = scan
        self.history = []
        self.observe(frozen(scan(doc)))

    def keep(self,actual,expected):
        check(frozen(actual)==expected, ('wrong specialist answer',len(self.history)))
        self.history.append((actual,expected))

    def observe(self,expected):
        self.keep(self.obj.value(),expected)
        self.keep(self.obj.value(),expected)

    def edit(self,a,b,data,expected=None):
        old = self.document
        check(0<=a<=b<=len(old), 'edit bounds')
        self.document = old[:a]+data+old[b:]
        if expected is None:
            expected = frozen(self.scan(self.document))
        self.keep(self.obj.replace(a,b,bytes(bytearray(data))),expected)
        self.observe(expected)

    def drop(self):
        self.observe(frozen(self.scan(self.document)))
        enabled = gc.isenabled()
        gc.disable()
        try:
            try:
                owner = weakref.ref(self.obj)
            except TypeError:
                check(sys.getrefcount(self.obj)==2, 'engine still referenced')
                owner = None
            del self.obj
            if owner is not None:
                check(owner() is None, 'engine release required GC')
        finally:
            if enabled:
                gc.enable()
        for result,snapshot in self.history:
            check(frozen(result)==snapshot, 'previous reply changed')
        return len(self.history)


def splits(doc,scan,merge,rng):
    alphabet = bytes(range(256))
    count = 0
    for data in (b'',b'\x00',b'\xff',b'\r\n\x00\xff\n',b'aaaaabaaaaab',
                 alphabet,alphabet[::-1],doc[:144],doc[-144:]):
        for i in range(len(data)+1):
            check_parts(scan,merge,data,i,rng.randrange(i,len(data)+1))
            count += 1
    for n in range(1,129):
        pivot = rng.randrange(len(doc)+1)
        data = rng.randbytes(n)+doc[max(pivot-96,0):pivot+96]+rng.randbytes(129-n)
        i,j = sorted(rng.randrange(len(data)+1) for _ in range(2))
        check_parts(scan,merge,data,i,j)
        count += 1
    return count


def change_other(client,round_no,rng,snippet):
    doc = client.document
    n = len(doc)
    a = rng.randrange(n+1)
    b = rng.randrange(a,n+1)
    k = round_no%12
    if k==0:
        client.edit(0,n,b'')
    elif k==1:
        client.edit(0,0,bytes(range(256))*16+snippet)
    elif k==2:
        client.edit(n,n,rng.randbytes(4097))
    elif k==3:
        client.edit(a,a,b'')
    elif k==4:
        client.edit(a,b,doc[a:b])
    elif k==5:
        client.edit(0,min(1,n),b'\x00\xff')
    elif k==6:
        client.edit(a,b,b'')
    elif k==7:
        client.edit(0,n,rng.randbytes(8191))
    elif k==8:
        client.edit(4095,4097,snippet+b'\r\n\x80')
    elif k==9:
        client.edit(max(0,n-1),n,b'')
    elif k==10:
        client.edit(a,b,rng.randbytes(131))
    else:
        client.edit(0,0,snippet+rng.randbytes(37))


def exercise(special,case,seed,expected):
    doc,scan,merge,edits = case
    rng = Random(seed)
    split_count = splits(doc,scan,merge,rng)
    main = Client(special,doc,scan,merge)
    other = Client(special,b'',scan,merge)
    twin = Client(special,doc,scan,merge)
    twin.edit(0,len(doc),b'\xff\x00'+bytes(range(256)))
    main.observe(expected[0])
    saved = twin.drop()
    for i,change in enumerate(edits):
        a,b,data = change
        old = main.document
        sample = old[max(0,a-80):a]+data[:96]+old[b:b+80]
        main.edit(a,b,data,expected[i+1])
        change_other(other,i,rng,sample)
        main.observe(expected[i+1])
        # Test exact splice seams on each resulting document in addition
        # to the arbitrary small byte-string splits.
        now = main.document
        prefix = scan(now[:a])
        middle = scan(data)
        suffix = scan(now[a+len(data):])
        for part in (prefix,middle,suffix):
            frozen(part)
        left,right = merge(prefix,middle),merge(middle,suffix)
        frozen(left)
        frozen(right)
        check(frozen(merge(left,suffix))==expected[i+1], 'left splice merge')
        check(frozen(merge(prefix,right))==expected[i+1], 'right splice merge')
        split_count += 1
    saved += main.drop()
    for step in range(len(edits),192):
        change_other(other,step,rng,doc[:73])
    saved += other.drop()
    return split_count,saved


def verify(cases,special):
    references = {}
    for seed in (1,2):
        label,case = sample(cases,seed)
        stats,expected = oracle(case)
        checks,saved = exercise(special,case,seed,expected)
        references[seed] = label,stats,expected
        print(seed,label,stats,'split tests',checks,'retained replies',saved,flush=True)
    for seed in (2,1):
        label,case = sample(cases,seed)
        stats,expected = oracle(case)
        check((label,stats,expected)==references[seed], 'rebuild discrepancy')
    print('Both rebuilds matched.')
