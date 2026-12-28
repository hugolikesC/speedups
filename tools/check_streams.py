"""Check independent job execution against 99 existing applications.

Run on a trusted source tree with Python -I -B -S. The regular mode uses
the working package. --wheel uses only the provided wheel for that package.
This is a differential correctness check. It publishes no tuning timings.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "benchmarks" / "accelerator"
DECLARATIONS = "88355028900c942f422ca55524fc998735223d0754b43c6cd4eb4232f2a617e5"
SEED = 197234029
FULL_PANEL = "5db53225c941c24d0252d4ec4fef9b1e2a7d28c48a02e2e5a0a890bc234c1d2a"

sys.path.insert(0, str(PANEL))
try:
    import oracle as o
    import study as s
finally:
    sys.path.pop(0)


def require(value, message):
    if not value:
        raise ValueError(message)


def declarations():
    raw = (PANEL / "declared" / "contracts.json").read_bytes()
    require(sha256(raw).hexdigest() == DECLARATIONS, "different range declarations")
    data = json.loads(raw)
    require(set(data) == set(o.CODES), "missing declarations")
    return {code: row["size"] or None for code, row in data.items()}


def source(engine, app, initial, k):
    first = (engine.watch(app.score, dict(initial)) if initial
             else engine.map(app.score))
    result = first.then(app.post)
    return result.top(k) if k else result


def stream(initial, frames):
    if not initial:
        return tuple(items for _, items in frames)
    return tuple((items, dict(changes)) for changes, items in frames)


def previous(app, family, initial, labels=None):
    """Existing Python control, adapted to the public stream job input."""
    def compute(job):
        if family == "PLAIN":
            frames = tuple(((), items) for items in job)
        else:
            frames = tuple((tuple((changes or {}).items()), items) for items, changes in job)
        values = s.c.direct(app, family, (initial, frames))
        if labels is None:
            return values
        return tuple(json.dumps(dict(zip(labels, row, strict=True)), ensure_ascii=False,
                                separators=(",", ":")).encode("utf-8")
                     for row in values)
    return compute


def check_plan(program, job, size, expected, tag, counts, *, baseline, encoded=False):
    plan = program.streams(integers=True, size=size, baseline=baseline)
    methods = ("reference", "configured", "integers") + (("table",) if size else ())
    require(plan.methods == methods, f"{tag} methods")
    initial = program.fields
    before = s.fingerprint(job)

    def check(result):
        if encoded:
            require(type(result) is tuple and all(type(row) is bytes for row in result)
                    and result == expected, f"{tag} JSON")
        else:
            o.compare(result, expected)
        require(program.fields == initial, f"{tag} parent fields")
        require(s.fingerprint(job) == before, f"{tag} frame mutation")
        counts["comparisons"] += 1

    for method in methods:
        check(plan.run(method, job))
        counts[method] += 1

    # Calibrate on a prefix for API coverage only. Scoring new work and
    # estimating payback are separate, controlled experiments.
    selected = plan.tune((job[:2],))
    check(selected(job))
    saved = selected.profile(tag)
    restored = plan.restore(saved, revision=tag)
    require(restored.decisions == selected.decisions and not restored.timings
            and restored.elapsed_ns == 0, f"{tag} restored choice")
    check(restored(job))
    counts["plans"] += 1


def run(engine, codes, custom):
    sizes = declarations()
    locked = s.locked(PANEL)
    counts = Counter()
    evidence = sha256()
    for code in codes:
        family = o.FAMILY[code]
        app = s.load(PANEL / code / "workload.py", code, locked["apps"][code])
        _, k = o.descriptor(app, family)
        for kind, payload in o.generate(app, family, SEED, k).items():
            tag = f"{code}-{kind}"
            expected, facts = o.answer(app, family, payload, k)
            initial, frames = payload
            program = source(engine, app, initial, k)
            job = stream(initial, frames)
            check_plan(program, job, sizes[code], expected, tag, counts,
                       baseline=previous(app, family, initial) if custom else None)
            evidence.update(s.wire([tag, sizes[code], facts]))
            counts["frames"] += len(frames)
            counts["positions"] += facts["inputs"]
            counts["jobs"] += 1
            if k:
                # Independent UTF-8 and escaping oracle for the whole response.
                labels = tuple(f'place "{i}" \u2605' for i in range(1, k + 1))
                reference = tuple(json.dumps(dict(zip(labels, row)), ensure_ascii=False,
                                             separators=(",", ":")).encode("utf-8")
                                  for row in expected)
                rendered = program.emit(labels, style="object")
                check_plan(rendered, job, sizes[code], reference, tag + "-json",
                           counts, encoded=True,
                           baseline=previous(app, family, initial, labels) if custom else None)
                for reply in reference:
                    evidence.update(sha256(reply).digest())
                counts["json"] += 1
        counts["applications"] += 1
        if counts["applications"] % 11 == 0:
            print("Checked through", code, flush=True)
    if codes == o.CODES:
        require(counts["jobs"] == 198 and counts["json"] == 66 and counts["plans"] == 264,
                "missing jobs")
        require(counts["comparisons"] == 1418 and counts["table"] == 98,
                "missing route comparisons")
        require(evidence.hexdigest() == FULL_PANEL, "unexpected input or answer digest")
    return dict(seed=SEED, sha256=evidence.hexdigest(), counts=dict(counts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true",
                        help="build and load trusted local C sources in a temporary directory")
    parser.add_argument("--wheel", type=Path, help="use a trusted local wheel for the package")
    parser.add_argument("--baseline", action="store_true",
                        help="use the earlier direct Python loop as the planner reference")
    parser.add_argument("--only", nargs="+", choices=o.CODES, metavar="CODE")
    args = parser.parse_args()
    if not sys.dont_write_bytecode or not __debug__:
        parser.error("use -B and do not use -O")
    origin = args.wheel.resolve(strict=True) if args.wheel else ROOT
    if args.wheel and (origin.suffix != ".whl" or not origin.is_file()):
        parser.error("expected a local wheel")
    sys.path.insert(0, str(origin))
    from speedups.accelerator import Accelerator
    require(Path(sys.modules["speedups.accelerator"].__file__) ==
            origin / "speedups" / "accelerator.py", "unexpected package origin")
    with TemporaryDirectory() as folder:
        if args.native:
            engine = Accelerator.from_native(*Accelerator.build_all(folder))
            require(engine.integers(abs, abs).backend == "native", "integer extension inactive")
        else:
            engine = Accelerator()
        evidence = run(engine, tuple(args.only) if args.only else o.CODES, args.baseline)
    print(json.dumps(evidence, sort_keys=True))


if __name__ == "__main__":
    main()
