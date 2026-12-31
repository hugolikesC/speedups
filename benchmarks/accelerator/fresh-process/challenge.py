"""Drive the test-only Rust validator and cross-check every Python candidate."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check
import differential
import direct
import roster
import wire

EXTRA = {"rect": ["BO", "BU", "CJ", "G", "AE", "AY"],
         "text": ["BP", "BW", "CO", "R", "AM", "BD"],
         "reach": ["BQ", "BY", "CR", "V", "AN", "BH"],
         "span": ["BJ", "BT", "CI", "D", "AA", "AS"]}


def challenges(kind):
    for code in EXTRA[kind]:
        src = HERE / "challenges" / kind / code / "stress.py"
        spec = spec_from_file_location(f"probes_{kind}_{code}", src)
        m = module_from_spec(spec)
        spec.loader.exec_module(m)
        seen = set()
        for label, data, qs in m.cases():
            assert re.fullmatch("[a-z][a-z0-9_-]{1,40}", label) and label not in seen, (kind, code, label)
            seen.add(label)
            assert len(data) <= 4096 and len(qs) <= 240
            if kind == "reach":
                assert sum(map(len, data)) <= 16000
            yield code + "/" + label, data, qs
        assert len(seen) == 12, (kind, code)


def limits(kind):
    """Exercise the actual study limits with independently tractable answers."""
    n, q = (8192, 8192) if kind == "reach" else (131072, 32768)
    if kind == "rect":
        data = ((-2**31, 2**31-1), (-2**31, -2**31), (12, 0), (2**31-1, 1)) * (n//4)
        req = tuple((i, i+4, -2**31, 2**31-1) for i in range(q))
        yield "max.rect", data, req
        yield "max.rect.sums", data, ((0, n, -2**31, -1), (0, n, 12, 13), (0, n, 200, 2**31-1))
    elif kind == "text":
        data = bytes(range(256))*(n//256)
        req = tuple((i, i+65, data[i:i+64]) for i in range(q))
        yield "max.text", data, req
        yield "max.text.overlap", b"z"*n, ((0,n,b"z"), (0,n,b"z"*64), (0,n,b"zz"))
    elif kind == "reach":
        data = tuple(((i+1)%n,)*6 for i in range(n))
        yield "max.reach", data, tuple((i, (i+2)%n) for i in range(q))
        yield "max.reach.deep", data, ((0,n-1),(n-1,n-2),(2,1))
    else:
        data = (2**31-1,)*n
        yield "max.span", data, tuple((i, i+i%12) for i in range(q))
        yield "max.span.sums", data, ((0,n), (0,n-1), (1,n))


def run(options):
    counts = Counter()
    pairs = Counter()
    seen = set()
    with tempfile.TemporaryFile() as stream:
        for kind in roster.PYTHON:
            methods = [(k, roster.get("algorithms", kind, k)) for k in roster.PYTHON[kind]]
            def inspect(label, d, qs, test_python):
                blob = wire.encode(kind, d, qs)
                assert check.same(wire.decode(blob), (kind, d, qs)), (kind, label)
                expected = direct.SOLVE[kind](d, qs)
                wire_answer = wire.output(kind, expected)
                if test_python:
                    for k, func in methods:
                        assert check.same(func(d, qs), expected), (kind, label, k)
                    pairs["python"] += len(qs)*len(methods)
                if options.verbose:
                    print(sum(counts.values()), kind, label, len(d), len(qs), flush=True)
                stream.write(struct.pack("<II",len(blob),len(wire_answer)))
                stream.write(blob)
                stream.write(wire_answer)
                seen.add(sha256(blob).digest())
                counts[kind] += 1
                pairs["reference"] += len(qs)
            if not options.extra_only:
                for i, (data, qs) in enumerate(differential.cases(kind, options.small, True)):
                    inspect(str(i), data, qs, False)
                for label, data, qs in limits(kind):
                    inspect(label, data, qs, True)
            if not options.skip_extra:
                for label, data, qs in challenges(kind):
                    inspect(label, data, qs, True)
        stream.write(bytes(4))
        print(dict(counts), "distinct inputs", len(seen), dict(pairs), flush=True)
        for program in options.validators:
            stream.seek(0)
            subprocess.run([program.resolve()], stdin=stream, check=True, timeout=180)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("validators", nargs="*", type=Path)
    parser.add_argument("--small", type=int, default=320)
    parser.add_argument("--verbose", action="store_true")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--skip-extra", action="store_true")
    group.add_argument("--extra-only", action="store_true")
    run(parser.parse_args())
