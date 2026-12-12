#!/usr/bin/env python3
"""Deterministic differential checks against ordinary integer arithmetic."""
import argparse
from importlib import import_module
import json
from random import Random

if __package__:
    from . import bounded, check_bounded, modular, prefix, ratios, ranking, quotient_batch
else:
    import bounded, check_bounded, modular, prefix, ratios, ranking, quotient_batch

MODULES = {"bounded": check_bounded, "prefix": prefix, "ratios": ratios, "modular": modular, "ranking": ranking,
           "batch": quotient_batch}


class _ModularNative:
    check = staticmethod(modular.check_native)
    bench = staticmethod(modular.bench_native)


def implementations(only=None, native=False):
    picked = dict(MODULES)
    if native or only == "mod-c":
        picked["mod-c"] = _ModularNative
    if native or only == "native":
        picked["native"] = import_module(".native",__package__) if __package__ else import_module("native")
    return {only:picked[only]} if only else picked


def _cross_check():
    """Exercise agreements between APIs with different arithmetic paths."""
    rng = Random(19283)
    count = 0
    for bits in (1,7,31,63,64,127,128,129,769,1024,4095,4096,4097,8121):
        for i in range(12):
            a = rng.getrandbits(bits) * (-1 if i & 1 else 1)
            b = (rng.getrandbits(bits) or 1) * (-1 if i & 2 else 1)
            k = (rng.getrandbits(bits) or 1) * (-1 if i & 4 else 1)
            s = rng.randrange(2*bits + 1)
            width = min(bits,64)
            x = a*b
            shifted = prefix.high_product(a,b,s)
            q = bounded.mul_div(a,b,1<<s)
            if q != shifted or q != x >> s:
                raise AssertionError("inconsistent product floors")
            if prefix.high_product_round_even(a,b,s) != ratios.scaled_round_even(x,1,-s):
                raise AssertionError("inconsistent product rounding")
            if bounded.compare_products(a,b,q,1<<s) < 0:
                raise AssertionError("lower quotient boundary exceeded")
            if bounded.compare_products(a,b,q+1,1<<s) >= 0:
                raise AssertionError("upper quotient boundary exceeded")
            if bounded.mul_div(a,1<<s,k) != ratios.scaled_ratio(a,k,s):
                raise AssertionError("scaled quotients disagree")
            batch = (a,b,-b,0,k,-a)
            if quotient_batch.scaled_ratios(batch,k,s) != [ratios.scaled_ratio(v,k,s) for v in batch]:
                raise AssertionError("shared denominator mismatch")
            if ratios.scaled_divmod(a,b,-s) != divmod(a,b<<s):
                raise AssertionError("negative scale remainder mismatch")
            hi = modular.modular_high(a,b,bits,width)
            if hi != prefix.high_product(a,b,bits-width) & ((1<<width)-1):
                raise AssertionError("modular high word mismatch")
            r = x % (1<<bits)
            distance = min(r,(1<<bits)-r)
            words = modular.distance_words(a,b,bits)
            if tuple(words) != (distance.bit_length(),distance>>max(0,distance.bit_length()-64),
                                distance & ((1<<64)-1)):
                raise AssertionError("wrong distance words")
            if not modular.distance_at_least(a,b,bits,distance):
                raise AssertionError("rejected equal threshold")
            if modular.distance_at_least(a,b,bits,distance+1):
                raise AssertionError("accepted strict threshold")
            count += 1
    return {"cases":count}


def check(only=None, native=False):
    if not __debug__:
        raise RuntimeError("Run without -O so all differential checks are active")
    report = {}
    for key,mod in implementations(only,native).items():
        info = mod.check()
        if not isinstance(info.get("cases"),int) or info["cases"]<=0:
            raise AssertionError(f"{key} returned no checks")
        report[key] = info
    if not only:
        report["cross"] = _cross_check()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json",action="store_true",help="print a machine-readable report")
    parser.add_argument("--native",action="store_true",help="also build and check the optional C11/GMP path")
    parser.add_argument("--only",choices=[*MODULES,"native","mod-c"],help="select a single family")
    opts = parser.parse_args()
    result = check(opts.only,opts.native)
    if opts.json:
        print(json.dumps(result,sort_keys=True))
    else:
        for family,row in result.items():
            print(f"PASS {family:9} {row['cases']:>6,} cases")
        print(f"PASS {sum(row['cases'] for row in result.values()):,} total cases")


if __name__ == "__main__":
    main()
