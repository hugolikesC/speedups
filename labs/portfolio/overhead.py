"""Estimate the per-call dispatch overhead using two identity implementations."""

import argparse
import json
import platform
from random import Random
from statistics import median

if __package__:
    from .bench import trial
    from .cases import Case
else:
    from bench import trial
    from cases import Case


def identity(value):
    return value


def same(value):
    return value


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--calls", type=int, default=50000)
    p.add_argument("--rounds", type=int, default=7)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    if min(args.calls, args.rounds) <= 0:
        p.error("Use positive counts")
    case = Case(None, (identity, same), lambda x: x & 7)
    report = trial(case, range(args.calls), args.rounds, 1, Random(1729))
    per_call = {k: median(v) / args.calls for k, v in report["trials_ns"].items()}
    fixed = min(per_call["identity"], per_call["same"])
    extra = {k: per_call[k] - fixed for k in ("online", "keyed")}
    if args.json:
        print(json.dumps(dict(python=platform.python_version(), calls=args.calls,
                              rounds=args.rounds, ns_per_request=per_call,
                              extra_ns=extra, trials_ns=report["trials_ns"]), indent=2))
    else:
        print(f"{args.calls} identity calls, median over {args.rounds} rounds")
        print(f"Fixed {fixed:.1f} ns/call, added online {extra['online']:.1f} ns/call, "
              f"added with eight keys {extra['keyed']:.1f} ns/call")


if __name__ == "__main__":
    main()
