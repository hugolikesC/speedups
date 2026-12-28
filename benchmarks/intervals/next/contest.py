"""Source enrollment and exact development ranking for the shared Interval API."""
from fractions import Fraction
from functools import partial
import importlib.util
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT.parent)]
import bulk_trials as bulk
from bulk_trials import e, t
import guard
import training

CODES = tuple((chr(64 + i//26) if i >= 26 else "") + chr(65 + i%26) for i in range(99))
FILES = ("PLAN.md", "README.md", "contest.py", "trial.py", "guard.py", "training.py", "extra.py",
         "tables.py", "check.py", "../interval.py", "../API.md", "../adapters.py", "../compare.py",
         "../PLAN.md", "../../bulk_trials.py", "../../BULK.md", "../../edit_trials.py",
         "../../sequence_trials.py", "../../sets/AT/validate.py", "../../runs/BN/validate.py",
         "../../lookups/CH/validate.py")
Base = t.module(ROOT, "interval.py").Interval


def freeze(base, failures):
    t.need(type(failures) is dict and set(failures) <= set(CODES)
           and all(type(x) is str and x.isprintable() and x.strip() for x in failures.values()),
           "public single-line reasons by assignment")
    slots = {}
    for code in CODES:
        file = base / code / "candidate.py"
        h = t.digest(file.read_bytes()) if file.is_file() else None
        status = "excluded" if code in failures else ("candidate" if h else "missing")
        slots[code] = dict(status=status, sha256=h,
                           reason=failures.get(code, "" if h else "No candidate.py"))
    return dict(format="interval-contest-v1", sources=e.pins(HERE, FILES), slots=slots)


def unchanged(base, manifest):
    declared = {k: v["reason"] for k, v in manifest["slots"].items() if v["status"] == "excluded"}
    bulk.exact(manifest, freeze(base, declared), "frozen source or roster changed")


def candidate(base, code, fingerprint):
    path = base / code / "candidate.py"
    source = path.read_bytes()
    t.need(t.digest(source) == fingerprint, code + " source mismatch")
    spec = importlib.util.spec_from_file_location("_interval_next_" + code, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    exec(compile(source, str(path), "exec"), mod.__dict__)
    t.need(callable(mod.make), code + " missing make")
    return partial(mod.make, Base)


def adapted(make):
    # The public module loader caches by path. Never modify its shared namespace.
    spec = importlib.util.spec_from_file_location("_private_adapter", ROOT / "adapters.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.Interval = make
    return {f: partial(mod.make, f) for f in training.FAMILIES}


def evidence(sample, answers):
    spec, requests = sample
    t.need(type(spec) is tuple and type(requests) is list
           and len(requests) == len(answers) > 0, "stream shape")
    stamps = list(map(bulk.stamp, answers))
    return dict(requests=len(requests), input=bulk.signature(sample),
                output=e.answers(stamps, bytes)), stamps


def development():
    streams = {}
    for family, profile, sample, answers in training.streams():
        key = f"{family}/{profile}"
        info, stamps = evidence(sample, answers)
        streams[key] = sample, info, stamps
    t.need(list(streams) == [f"{f}/{k}" for f in training.FAMILIES for k in training.PROFILES],
           "training design")
    return streams


def check_call(factory, sample, stamps):
    engine = factory(sample[0])
    kept = []
    for i, (request, want) in enumerate(zip(sample[1], stamps, strict=True)):
        kept.append(engine.apply(request))
        t.need(bulk.stamp(kept[-1]) == want, ("immediate reply", i))
    del engine
    e.compare(kept, stamps, bulk.stamp, "retained replies")


def screen(make, streams):
    stage = "opaque operations"
    try:
        guard.audit(make)
        stage = "nullable and type-sensitive values"
        guard.nullable(make)
        stage = "adapter construction"
        methods = adapted(make)
        for key, (sample, info, stamps) in streams.items():
            stage = key
            check_call(methods[key.split("/")[0]], sample, stamps)
            t.need(info["input"] == bulk.signature(sample), "changed immutable input")
    except Exception:
        return stage
    return None


def preflight(base, manifest):
    unchanged(base, manifest)
    streams = development()
    t.need(screen(Base, streams) is None, "reference failed the contract checks")
    registry = {}
    for code in CODES:
        original = manifest["slots"][code]
        if original["status"] != "candidate":
            registry[code] = original
            continue
        try:
            make = candidate(base, code, original["sha256"])
        except Exception:
            reason = "import or factory"
        else:
            reason = screen(make, streams)
        registry[code] = dict(original, status="rejected" if reason else "eligible", reason=reason or "")
    unchanged(base, manifest)
    return dict(frozen=t.fingerprint(manifest), slots=registry,
                inputs={key: value[1] for key, value in streams.items()})


def eligible(base, manifest, checked):
    unchanged(base, manifest)
    t.need(set(checked) == {"frozen", "slots", "inputs"} and checked["frozen"] == t.fingerprint(manifest)
           and set(checked["slots"]) == set(CODES), "preflight mismatch")
    methods = []
    for code in CODES:
        entry = checked["slots"][code]
        original = manifest["slots"][code]
        if original["status"] != "candidate":
            bulk.exact(entry, original, "altered enrollment")
        else:
            t.need(set(entry) == set(original) and entry["sha256"] == original["sha256"],
                   "changed candidate")
            if entry["status"] == "eligible":
                t.need(entry["reason"] == "", "malformed admission")
                methods.append(code)
            else:
                t.need(entry["status"] == "rejected" and type(entry["reason"]) is str and
                       entry["reason"] and entry["reason"].isprintable(), "missing rejection")
    streams = development()
    bulk.exact(checked["inputs"], {k: v[1] for k, v in streams.items()}, "training fixtures")
    return methods, streams


def twice(case, method, field=0):
    ns = sorted(pair[field] for pair in case["ns"][method])
    return ns[len(ns)//2-1] + ns[len(ns)//2]


def rank(record):
    """All family sizes are equal. Compare products before taking any roots."""
    scores = {}
    for code in record["methods"][1:]:
        groups = {}
        for family in training.FAMILIES:
            rows = [row for key, row in record["cases"].items() if key.startswith(family + "/")]
            t.need(len(rows) == len(training.PROFILES), "family size")
            groups[family] = prod(Fraction(twice(row, "Generic"), twice(row, code)) for row in rows)
        scores[code] = groups
    return sorted(scores, key=lambda m: (-min(scores[m].values()), -prod(scores[m].values()),
                                         CODES.index(m))), scores


def choice(data, checked):
    record = e.unseal(data)
    t.need(record["stage"] == "development" and record["runtime"]["python"].startswith("3.13."),
           "select on 3.13 development only")
    order, scores = rank(record)
    t.need(order, "no eligible candidate")
    winner = order[0]
    products = {m: {f: [v.numerator, v.denominator] for f, v in by_family.items()}
                for m, by_family in scores.items()}
    return dict(selected=winner, sha256=checked["slots"][winner]["sha256"],
                development=data["sha256"], ranking=order, products=products)
