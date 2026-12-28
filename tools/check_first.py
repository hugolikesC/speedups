"""Compare the first frame and a complete first job against independent answers.

Run with Python -I -B -S from a trusted checkout. The optional wheel must
match its package sources exactly. This command collects no timings.
"""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import BuiltinFunctionType

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "benchmarks" / "accelerator"
LOCK = "7706cc5058d85d16e3dcef924819ac95dd02efc431db57ef065591a4f960bd31"
SEED = 75437891
FULL_PANEL = "31996cd6c1589b93055049ce0201520e6f6c2ad3580e7f0d6b203357c7cb6d53"

sys.path.insert(0, str(PANEL))
try:
    import oracle as o
    import study as s
finally:
    sys.path.pop(0)


def package(origin):
    if origin != ROOT:
        sys.path.insert(0, str(ROOT / "tools"))
        try:
            from check_wheel import verify_archive
            with redirect_stdout(sys.stderr):
                verify_archive(origin, ROOT)
        finally:
            sys.path.pop(0)
    sys.path.insert(0, str(origin))
    from speedups.accelerator import Accelerator
    o.need(Path(sys.modules["speedups.accelerator"].__file__) ==
           origin / "speedups" / "accelerator.py", "unexpected accelerator import")
    return Accelerator


def public(engine, app, k, payload, native):
    """Check dispatch as well as results. Catch a silent portable fallback."""
    if not native:
        return engine.first_integers(app.score, app.post, payload, k=k or None)
    factory = engine._native.program
    first = factory.first
    calls = 0

    def count(*args):
        nonlocal calls
        calls += 1
        return first(*args)

    factory.first = count
    try:
        result = engine.first_integers(app.score, app.post, payload, k=k or None)
    finally:
        factory.first = first
    o.need(calls == 1, "public call did not use exactly one native job")
    return result


def check(engines, raw, app, k, payload, expected, tag, counts, evidence):
    pin = o.stamp(payload)
    evidence.update(s.wire([tag, k, pin, o.stamp(expected)]))
    if k:
        # Distinct labels exercise escaping and non-ASCII text in the same object.
        labels = tuple(f'place "{i}" \u2605\\\t' for i in range(1, k+1))
        encoded = tuple(json.dumps(dict(zip(labels, row, strict=True)), ensure_ascii=False,
                                   separators=(",", ":")).encode("utf-8")
                        for row in expected)
        evidence.update(s.wire([sha256(data).hexdigest() for data in encoded]))

    def compare(engine, result, job):
        o.compare(result, expected)
        o.need(o.stamp(job) == pin, "input changed")
        counts["tuples"] += 1
        if k:
            writer = engine.objects()
            got = tuple(writer.encode(dict(zip(labels, row, strict=True))) for row in result)
            o.need(all(type(item) is bytes for item in got) and got == encoded, "JSON differs")
            counts["json"] += 1

    for engine in engines:
        job = o.fresh(payload)
        compare(engine, public(engine, app, k, job, raw is not None), job)
        counts["verified" if engine.verify else "default"] += 1
    if raw is not None:
        job = o.fresh(payload)
        compare(engines[0], raw(app.score, app.post, k, job), job)
        counts["core"] += 1


def run(engines, raw, codes):
    o.need(sha256((PANEL / "sources.json").read_bytes()).hexdigest() == LOCK,
           "unexpected application manifest")
    locked = s.locked(PANEL)
    counts = Counter()
    evidence = sha256(s.wire([LOCK, SEED]))
    for code in codes:
        family = o.FAMILY[code]
        app = s.load(PANEL / code / "workload.py", code, locked["apps"][code])
        _, k = o.descriptor(app, family)
        for kind, payload in o.generate(app, family, SEED, k).items():
            tag = f"{code}-{kind}"
            expected, facts = o.answer(app, family, payload, k)
            initial, frames = payload
            for scope, job, answer in (("first", (initial, frames[:1]), expected[:1]),
                                       ("whole", payload, expected)):
                try:
                    check(engines, raw, app, k, job, answer, tag+"-"+scope, counts, evidence)
                except Exception as error:
                    raise AssertionError(f"{tag} {scope} failed") from error
            counts["frames"] += len(frames)
            counts["positions"] += facts["inputs"]
            counts["first_positions"] += len(frames[0][1])
            counts["jobs"] += 1
        counts["applications"] += 1
        if counts["applications"] % 11 == 0:
            print("Checked through", code, file=sys.stderr, flush=True)
    if codes == o.CODES:
        routes = 3 if raw else 2
        o.need(counts["jobs"] == 198 and counts["default"] == counts["verified"] == 396,
               "incomplete public coverage")
        o.need(counts["core"] == (396 if raw else 0), "incomplete core coverage")
        o.need(counts["tuples"] == 396 * routes and counts["json"] == 132 * routes,
               "incomplete answer coverage")
        o.need(counts["first_positions"] == 34237 and counts["frames"] == 6177 and
               counts["positions"] == 1045227, "unexpected input coverage")
        o.need(evidence.hexdigest() == FULL_PANEL, "unexpected inputs or answers")
    return dict(seed=SEED, sha256=evidence.hexdigest(), counts=dict(counts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", type=Path, help="use a trusted wheel matching this checkout")
    parser.add_argument("--native", action="store_true", help="build local C engines and check dispatch")
    parser.add_argument("--only", nargs="+", choices=o.CODES, metavar="CODE")
    args = parser.parse_args()
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__):
        parser.error("use -I -B -S without -O")
    if args.only and len(set(args.only)) != len(args.only):
        parser.error("duplicate application")
    origin = args.wheel.resolve(strict=True) if args.wheel else ROOT
    if args.wheel and (not origin.is_file() or origin.suffix != ".whl"):
        parser.error("expected a local .whl file")
    Accelerator = package(origin)
    with TemporaryDirectory() as folder:
        if args.native:
            from speedups import fastobjects, fastprogram
            program = fastprogram.build(Path(folder) / "integer")
            objects = fastobjects.build(Path(folder) / "objects")
            engines = tuple(Accelerator.from_native(program_path=program, object_path=objects,
                                                    verify=verify) for verify in (False, True))
            for engine in engines:
                method = engine._native.program.first
                o.need(type(method) is BuiltinFunctionType and method.__name__ == "first",
                       "missing native first-job entry point")
            raw = engines[0]._native.program.first
        else:
            engines = (Accelerator(), Accelerator(verify=True))
            raw = None
        result = run(engines, raw, tuple(args.only) if args.only else o.CODES)
        for name, module in tuple(sys.modules.items()):
            if name == "speedups" or name.startswith("speedups."):
                o.need(Path(module.__file__).is_relative_to(origin / "speedups"),
                       f"unexpected origin for {name}")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
