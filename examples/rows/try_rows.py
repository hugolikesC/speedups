"""Compare checked FixedRows writers with direct rendering on a JSONL export."""

import argparse
from itertools import permutations
import json
from json.encoder import encode_basestring_ascii as quote
from operator import itemgetter
from pathlib import Path
from statistics import median
from time import perf_counter_ns as clock


def demo():
    """A queue monitor with 16 workers, occasional full refreshes and quiet ticks."""
    panel = {}
    for tick in range(120):
        refresh = range(16) if tick % 20 == 0 else () if tick % 10 == 0 else (tick % 16,)
        for i in refresh:
            name = f"worker-{i:02d}"
            pending = (7 * tick + 13 * i) % 28
            offline = (tick + i) % 17 == 0
            panel[name + ".pending"] = pending
            panel[name + ".state"] = "offline" if offline else "busy" if pending else "idle"
            panel[name + ".lag_ms"] = None if offline else pending * 35
        yield json.dumps(panel).encode("utf-8") + b"\n"


def integer(text):
    if len(text.lstrip("-")) > 19 or abs(value := int(text)) > 10**18:
        raise ValueError("integer outside [-10**18, 10**18]")
    return value


def reject_float(_):
    raise ValueError("floats and non-finite numbers are unsupported")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        if value is not None and type(value) not in (int, str):
            raise ValueError("expected only strings, integers and null as values")
        result[key] = value
    return result


def parse(lines):
    labels, rows = None, []
    for number, line in enumerate(lines, 1):
        try:
            obj = json.loads(line.decode("utf-8"), object_pairs_hook=unique, parse_int=integer,
                             parse_float=reject_float, parse_constant=reject_float)
            if type(obj) is not dict:
                raise ValueError("expected one JSON object")
            if labels is None:
                labels = tuple(obj)
                keys = set(labels)
            elif obj.keys() != keys:
                raise ValueError("missing or extra key compared with the first object")
            rows.append(tuple(map(obj.__getitem__, labels)))
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"invalid input on line {number} ({exc})") from None
    if not rows:
        raise ValueError("input has no records")
    return labels, rows


def direct(labels):
    """Sort and escape labels once. Render every value for every snapshot."""
    indices = list(range(len(labels)))
    order = sorted(indices, key=labels.__getitem__)
    gather = None if order == indices else itemgetter(*order)
    parts = [""] * (2 * len(labels) + 1)
    for i, key in enumerate(order):
        parts[2 * i] = ("],[" if i else "[[") + quote(labels[key]) + ","
    parts[-1] = "]]\n" if labels else "[]\n"

    def encode(row):
        values = gather(row) if gather else row
        parts[1::2] = [
            str(v) if type(v) is int else "null" if v is None else quote(v) for v in values
        ]
        return "".join(parts).encode("ascii")

    return encode


def run(args):
    start = clock()
    from speedups import FixedRows
    print(f"Import FixedRows   {(clock() - start)/1e6:.3f} ms")
    methods = {"direct": direct, "FixedRows": lambda keys: FixedRows(keys).encode}
    if args.library:
        start = clock()
        from speedups.fastrows import load
        imported = clock()
        make = load(args.library)
        loaded = clock()
        methods["native"] = lambda keys: make(keys).encode
        print(f"Import fastrows    {(imported - start)/1e6:.3f} ms")
        print(f"Load library       {(loaded - imported)/1e6:.3f} ms")

    start = clock()
    if args.input:
        with args.input.open("rb") as source:
            labels, rows = parse(source)
    else:
        labels, rows = parse(demo())
    prepared = clock()
    truth = [(json.dumps(sorted(zip(labels, row, strict=True)), ensure_ascii=True,
                         separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")
             for row in rows]
    checked = clock()
    print(f"Prepare snapshots  {(prepared - start)/1e6:.3f} ms")
    print(f"Build reference    {(checked - prepared)/1e6:.3f} ms")

    def measure(name):
        bind = methods[name]
        begin = clock()
        send = bind(labels)
        ready = clock()
        result = list(map(send, rows))
        done = clock()
        if result != truth or any(type(line) is not bytes for line in result):
            raise RuntimeError(f"{name} failed exact output verification")
        return ready - begin, done - ready, done - begin

    warm = {name: measure(name)[2] for name in methods}
    times = {name: [] for name in methods}
    orders = list(permutations(methods))
    for order in orders * (6 // len(orders)):
        for name in order:
            times[name].append(measure(name))

    print(f"\nVerified {len(rows):,} snapshots × {len(labels):,} labels, "
          f"{sum(map(len, truth)):,} output bytes per pass.")
    print("One warmup, then six fresh passes per method. Lower elapsed times win.")
    print("Method       Warmup ms    Setup µs    Write ms    Total ms    Direct / total")
    base = median(t[2] for t in times["direct"])
    for name, samples in times.items():
        setup, write, total = map(median, zip(*samples))
        direction = "faster" if total < base else "slower" if total > base else "tie"
        relative = "reference" if name == "direct" else f"{base/total:.3f}× {direction}"
        print(f"{name:<11} {warm[name]/1e6:>10.3f} {setup/1e3:>11.2f} "
              f"{write/1e6:>11.3f} {total/1e6:>11.3f}    {relative}")
    if args.output:
        send = methods.get("native", methods["FixedRows"])(labels)
        export = list(map(send, rows))
        if export != truth:
            raise RuntimeError("final export failed verification")
        with args.output.open("xb") as target:
            target.writelines(export)
        print("Wrote one verified export.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--input", type=Path, help="fixed-key UTF-8 JSONL file (defaults to queue demo)")
    parser.add_argument("--output", type=Path, help="new file for one verified JSONL export")
    parser.add_argument("--library", type=Path, help="trusted prebuilt _fastrows extension file")
    try:
        run(parser.parse_args())
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        parser.error(str(exc))
