"""Pair recipe-specific features with the shared selection study's whole-job protocol."""
import argparse
from pathlib import Path
import re
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
SELECTION = HERE.parent / "selection"
sys.path.insert(0, str(SELECTION))
import calibration as c
import driver as parent
import evidence as e
import experiment as x
import pinned as p
from pinned import need

TRAIN, HELD = 1153504721, 814497353
POLICIES = ("Tuned", "Shape", "Custom")
ARMS = ("Reference", *POLICIES)
LOCK = HERE / "sources.json"


def sources():
    return {code: (HERE / "features" / (code + ".py")).read_bytes() for code in p.CODES}


def manifest(features):
    local = "locality.py report.py selftest.py PLAN.md".split()
    common = "pinned.py calibration.py experiment.py driver.py evidence.py tables.py".split()
    need(set(features) == set(p.CODES) and not {TRAIN, HELD}.intersection(c.TRAIN + c.HELD),
         "feature coverage or seed reuse")
    files = [*(HERE / f for f in local), *(SELECTION / f for f in common)]
    return dict(format="locality-1", commit=p.COMMIT, package=p.PACKAGE, recipes=p.RECIPES,
                parent=p.PARENT, scripts={str(f.relative_to(HERE.parent)): p.digest(f.read_bytes())
                                          for f in files}, features=p.hashes(features), codes=p.CODES,
                train=TRAIN, held=HELD, profiles=c.PROFILES, guards=c.GUARDS, arms=ARMS,
                hash_seed=e.HASH_SEED)


def locked(features=None):
    pin = p.read(LOCK)
    need(p.wire(pin) == p.wire(manifest(sources() if features is None else features)),
         "source lock changed")
    return pin


def schedule(code, profile):
    return x.schedule(code, HELD, profile, arms=ARMS)


def annotate(group, infos, examples):
    x.inspect_samples(infos, examples)
    for info, data in zip(infos, examples, strict=True):
        value = group(data)
        need(type(value) is bool and group(data) is value, "feature must repeat an exact bool")
        info["custom"] = value


def key(name, info):
    return None if name == "Tuned" else info[name.lower()]


def choices(fits, info):
    return {m: c.name_for(fits[m], key(m, info)) for m in POLICIES}


def attempt(code, raw, feature, factory, tuner, *, clock=None, saved=None, train_only=False):
    row = dict(train=[], fits={}, jobs=[], failure=None)
    stage = "load"
    try:
        app = p.example(code, raw)
        stage = "feature"
        filename = "features/" + code + ".py"
        ns = {"__name__": "_locality_" + code, "__file__": filename}
        exec(compile(feature, filename, "exec", dont_inherit=True), ns)
        group = ns["group"]
        stage = "train"
        integrated = c.alternative(app, factory)
        train = x.inspect_train(app, integrated, seeds=(TRAIN,))
        annotate(group, train, c.training(app, seeds=(TRAIN,)))
        row["train"] = train
        models = {}
        groups = dict(c.POLICIES, Custom=group)
        for name in x.training_order(code, POLICIES):
            stage = "fit/" + name
            model, receipt = c.fit(
                app, factory, tuner, integrated, groups[name], seeds=(TRAIN,), clock=clock,
                inspect=lambda items: x.inspect_samples(train, items),
                saved=saved["fits"].get(name) if saved else None)
            c.validate(receipt, [key(name, info) for info in train])
            models[name], row["fits"][name] = model, receipt
        if train_only:
            return row
        methods = dict(Reference=app.direct, **{m: v.apply for m, v in models.items()})
        seen = {info["input"] for info in train}
        for profile in c.PROFILES:
            stage = profile

            def progress(suffix):
                nonlocal stage
                stage = profile + "/" + suffix

            job = x.held(app, HELD, profile, methods, models, schedule(code, profile), seen,
                         progress, clock, full=bool(saved))
            progress("feature")
            annotate(group, [job["info"]], [c.generated(app, HELD)[profile]])
            need(job["choices"] == choices(row["fits"], job["info"]), "different dispatch")
            row["jobs"].append(job)
    except (Exception, SystemExit) as exc:
        reason = str(exc) if type(exc) is p.Problem else type(exc).__name__
        row["failure"] = [stage, reason if re.fullmatch("[a-zA-Z0-9 _-]{1,80}", reason)
                          else "Exception"]
    return row


def verify_row(code, row):
    train, jobs, fits, failure = (row[k] for k in ("train", "jobs", "fits", "failure"))
    need(len(row) == 4 and type(train) is type(jobs) is list and type(fits) is dict, "record fields")
    order = x.training_order(code, POLICIES)
    n, f, j = len(c.PROFILES), len(order), len(c.PROFILES)
    if failure is not None:
        need(type(failure) is list and len(failure) == 2 and
             re.fullmatch("[a-zA-Z0-9 _-]{1,80}", failure[1]), "failure")
        stage = failure[0]
        if stage in ("load", "feature", "train"):
            n = f = j = 0
        elif stage.startswith("fit/"):
            f, j = order.index(stage[4:]), 0
        else:
            need(re.fullmatch(r"(local|turnover)(/feature|/[0-4]/(Reference|Tuned|Shape|Custom))?",
                              stage), "held failure")
            j = c.PROFILES.index(stage.split("/")[0])
    need(len(train) == n and set(fits) == set(order[:f]) and len(jobs) == j, "incomplete record")
    infos = train + [job["info"] for job in jobs]
    for info in infos:
        need(type(info["custom"]) is bool, "custom label")
        e.metadata({k: v for k, v in info.items() if k != "custom"})
    need(len(set(v["input"] for v in infos)) == len(infos), "repeated job")
    for name, receipt in fits.items():
        c.validate(receipt, [key(name, info) for info in train])
    for profile, job in zip(c.PROFILES, jobs):
        need(set(job) == {"info", "choices", "order", "ns"} and
             job["choices"] == choices(fits, job["info"]) and
             job["order"] == schedule(code, profile), "held identity")
        need(type(job["ns"]) is list and len(job["ns"]) == 5 and all(
            type(line) is list and len(line) == len(ARMS) and all(map(c.valid_ns, line))
            for line in job["ns"]), "held times")


def verify(data, pin):
    need(set(data) == {"freeze", "runtime", "rows"} and data["freeze"] == p.stamp(pin)
         and set(data["rows"]) == set(p.CODES), "record identity")
    for code in p.CODES:
        verify_row(code, data["rows"][code])
    return e.version(data["runtime"])


def replay(data, recipes, features, factory, tuner):
    for code in p.CODES:
        row = data["rows"][code]
        actual = attempt(code, recipes[code], features[code], factory, tuner, saved=row)
        need(p.wire(actual) == p.wire(x.logical(row)), "different replay for " + code)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--check", nargs="?", const="all", choices=("all", *p.CODES), metavar="CODE")
    mode.add_argument("--measure", action="store_true")
    for action in ("verify", "replay"):
        mode.add_argument("--" + action, nargs="+", type=Path, metavar="FILE")
    parser.add_argument("--source", type=Path, help="local export of the pinned selection source")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not sys.dont_write_bytecode or not __debug__:
        parser.error("use Python -B without -O")
    if args.measure != bool(args.out) or (args.out and (
            args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir())):
        parser.error("--measure requires --out with an unused path")
    features = sources()
    if args.freeze:
        p.snapshot(args.source)
        p.save(LOCK, manifest(features))
        return
    pin = locked(features)
    records = []
    for path in args.replay or args.verify or ():
        data = p.read(path)
        tag = verify(data, pin)
        print(path.name, tag, "verified", sum(r["failure"] is None for r in data["rows"].values()),
              "of", len(p.CODES), "complete")
        records.append(data)
    if args.verify:
        return
    env = parent.runtime() if args.measure else None
    package, recipes = p.snapshot(args.source)
    with p.runtime(package) as (factory, tuner):
        if args.replay:
            for path, data in zip(args.replay, records):
                replay(data, recipes, features, factory, tuner)
                print(path.name, "replayed")
            return
        codes = p.CODES if args.measure or args.check == "all" else (args.check,)
        rows = {}
        for code in codes:
            row = rows[code] = attempt(code, recipes[code], features[code], factory, tuner,
                                       train_only=not args.measure,
                                       clock=perf_counter_ns if args.measure else None)
            if row["failure"]:
                print(code, *row["failure"], file=sys.stderr, flush=True)
    count = sum(r["failure"] is None for r in rows.values())
    print(count, "of", len(rows), "complete")
    need(locked() == pin, "source drift")
    if args.measure:
        data = dict(freeze=p.stamp(pin), runtime=env, rows=rows)
        verify(data, pin)
        p.save(args.out, data)
    elif count != len(rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
