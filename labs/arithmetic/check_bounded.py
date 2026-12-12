"""Differential and timing checks for the bounded product APIs."""
from itertools import product
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from .bounded import compare_products, compare_ratios, mul_div
else:
    from bounded import compare_products, compare_ratios, mul_div


def _direct(a, b, c, d):
    p, q = a * b, c * d
    return (p > q) - (p < q)


def _original(a, b, d):
    return (a * b) // d


def _word(rng, bits):
    return (1 << (bits - 1)) | rng.getrandbits(bits - 1)


def _expect(actual, expected, tag):
    if actual != expected:
        raise AssertionError(f"incorrect result for {tag}")


def check():
    rng = Random(3413)
    cases = 0
    for a,b,c,d in product(range(-4,5),repeat=4):
        _expect(compare_products(a,b,c,d),_direct(a,b,c,d),"small product")
        cases += 1
        if b and d:
            # Independent rational ordering with denominator signs normalized.
            v = (a*d - b*c) * (b*d)
            _expect(compare_ratios(a,b,c,d),(v>0)-(v<0),"signed ratio")
            cases += 1
    for a,b,d in product(range(-5,6),repeat=3):
        if d:
            _expect(mul_div(a,b,d),_original(a,b,d),"small floor")
            cases += 1

    for n in (1,7,63,64,65,383,384,511,512,1023,1024,1025,2049,4096,8193):
        for i in range(12):
            a = _word(rng,n)
            b = _word(rng,max(1,n+i-5))
            c = _word(rng,max(1,n//3))
            d = _word(rng,max(1,n+b.bit_length()-c.bit_length()))
            if i & 1:
                a = -a
            if i & 2:
                b = -b
            if i & 4:
                c = -c
            if i & 8:
                d = -d
            for x,y in ((c,d),(b,a),(a+1,b-1),(a*b,1),(a*b+1,1),(a*b-1,1)):
                _expect(compare_products(a,b,x,y),_direct(a,b,x,y),"product tie or sign")
                cases += 1
            k = 1 << max(1,n//18)
            z = max(1, abs(a*b)//k)
            for denom in (d,z,z+1,-z,1-z,a*b,abs(a*b)+1,abs(a*b)-1):
                if denom:
                    _expect(mul_div(a,b,denom),_original(a,b,denom),"near integer floor")
                    cases += 1

    # Exact ties after cancellation of two 384-bit prefixes, with
    # neighbouring outcomes forced by changing just one unit.
    c = (1<<2047)+(1<<2043)+37
    for sign,eps in product((-1,1),(-1,0,1)):
        args=(sign*(c+7), 2*c, sign*c, 2*c+14+eps)
        _expect(compare_products(*args),_direct(*args),"long common prefix")
        cases += 1

    # Test both length separation and alignment when one side
    # is a large factor times one.
    a, b = (1 << 250000)+31, (1 << 250001)+29
    for args in [(a,b,1,1 << 500001),(a,b,b,a),(a,1,b,1),(1,-a,1,-b)]:
        _expect(compare_products(*args),_direct(*args),"extreme width imbalance")
        cases += 1
    for fn,args,exc in ((mul_div,(1,2,0),ZeroDivisionError),
                        (compare_ratios,(1,2,3,0),ZeroDivisionError),
                        (compare_ratios,(1,0,3,4),ZeroDivisionError),
                        (compare_products,(1,2.0,3,4),TypeError),
                        (mul_div,(1,2,"3"),TypeError)):
        try:
            fn(*args)
        except exc:
            cases += 1
        else:
            raise AssertionError("invalid arguments accepted")
    return {"cases":cases}


def _time(fn,fixture,repetitions):
    t = process_time_ns()
    for _ in range(repetitions):
        for args in fixture:
            fn(*args)
    return (process_time_ns()-t)/(len(fixture)*repetitions)


def _measure(label,bits,fns,fixture,reps,rounds):
    f,g = fns
    for args in fixture:
        _expect(f(*args),g(*args),label)
    timings = [[],[]]
    # Calibrate each method to avoid reporting a single clock tick as a trial.
    counts = [reps,reps]
    for i,fn in enumerate(fns):
        t = _time(fn,fixture,1)
        counts[i] = max(reps,min(512,int(150000/(len(fixture)*max(t,1)))))
    for trial in range(rounds):
        for i in (trial%2,1-trial%2):
            timings[i].append(_time(fns[i],fixture,counts[i]))
    return {"name":label,"bits":bits,"base_ns":median(timings[0]),
            "fast_ns":median(timings[1]),"trials":rounds,"inputs":len(fixture),
            "repeats":counts}


def bench(quick=True):
    rng = Random(87211)
    rows = []
    rounds = 3 if quick else 7
    for bits in ((256,4096,32768) if quick else (256,2048,8192,32768,131072)):
        count = 3 if bits>16384 else 8
        groups = [[],[],[],[]]
        for _ in range(count):
            a,b,c,d = (_word(rng,bits) for _ in range(4))
            groups[0].append((a,b,c,d))
            # Equivalent leading products, with the last factor perturbed
            # by one. No identical factor is available for cancellation.
            u, v = a >> 3, b >> 3
            groups[1].append((u*3,v*5,u*5,v*3+1))
            denom = _word(rng,2*bits-63)
            groups[2].append((a,b,denom))
            groups[3].append((a,b,a*b+1))
        # Full-width near ties get their own rows. They are usually slower.
        for label,fns,k in (("order ordinary",(_direct,compare_products),0),
                            ("order near tie",(_direct,compare_products),1),
                            ("mul_div 64-bit",(_original,mul_div),2),
                            ("mul_div near 1",(_original,mul_div),3)):
            rows.append(_measure(label,bits,fns,groups[k],1,rounds))
    return rows
