"""Whole-stream reference, calibration, testing and failure accounting."""
import gc
import re

import calibration as c
import pinned as p
from pinned import need

FORMAT = "recipe-selection-1"
ARMS = ("Reference", "Integrated", *c.POLICIES)
SAMPLES = tuple((seed, profile) for seed in c.HELD for profile in c.PROFILES)


def training_order(code, policies=c.POLICIES):
    return sorted(policies, key=lambda name: p.stamp([FORMAT, code, "fit", name]))


def schedule(code, seed, profile, arms=ARMS):
    need(len(arms) == len(set(arms)) == 4, "four arms required")
    def permute(key, values):
        return sorted(values, key=lambda value: p.stamp([FORMAT, code, seed, profile, key, value]))
    names = permute("names", arms)
    rows = [[names[(i+j) % 4] for j in (0, 1, 3, 2)] for i in range(4)]
    return [permute("warm", arms), *permute("rows", rows)]


def packed(value, limit):
    pending = [value]
    while pending:
        x = pending.pop()
        if type(x) is tuple:
            pending.extend(x)
        else:
            need(type(x) in (int, str, bytes, bool, type(None)), "unsupported nested value")
    raw = repr(value).encode("utf-8")
    need(len(raw) < limit, "size limit")
    return raw


def input_identity(data):
    need(type(data) is tuple, "payload type")
    frames = data[1] if len(data) == 2 else data
    need(type(frames) is tuple and 8 <= len(frames) <= 32, "frame count")
    body = packed(data, 2**21)
    return dict(frames=len(frames), size=len(body), input=p.digest(body))


def payload(data):
    return dict(input_identity(data), shape=c.shape(data))


def answer(data, n):
    need(type(data) is tuple and len(data) == n, "answer count")
    return packed(data, 2**20)


def reference(app, data):
    info = payload(data)
    raw = answer(app.direct(data), info["frames"])
    return dict(info, output=p.digest(raw), reply=len(raw)), raw


def inspect_train(app, integrated, seeds=c.TRAIN):
    training = []
    for item in c.training(app, seeds):
        meta, expected = reference(app, item)
        need(answer(integrated(item), meta["frames"]) == expected, "training disagreement")
        training.append(meta)
    need(len({item["input"] for item in training}) == len(training), "repeated training job")
    return training


def inspect_samples(train, examples):
    for expected, data in zip(train, examples, strict=True):
        need(all(expected[k] == value for k, value in payload(data).items()), "different training input")


def held(app, seed, profile, methods, models, order, seen, progress, clock=None, full=False):
    initial = c.generated(app, seed)[profile]
    info, expected = reference(app, initial)
    need(info["input"] not in seen, "repeated test input")
    seen.add(info["input"])
    choices = {label: model.name_for(initial) for label, model in models.items()}
    del initial
    ns = []
    for turn, row in enumerate(order if clock is not None or full else order[:1]):
        sample = []
        for name in row:
            progress(f"{turn}/{name}")
            fn = methods[name]
            data = c.generated(app, seed)[profile]
            need(all(info[k] == value for k, value in input_identity(data).items()), "different test input")
            re.purge()
            gc.collect(0)
            if clock is not None:
                start = clock()
                result = fn(data)
                elapsed = clock()-start
                need(c.valid_ns(elapsed), "timer resolution")
                sample.append(elapsed)
            else:
                result = fn(data)
            need(answer(result, info["frames"]) == expected, "held disagreement")
            del result, data
        if sample:
            ns.append(sample)
    return dict(info=info, choices=choices, order=order, ns=ns)


def attempt(code, raw, factory, tuner, *, clock=None, saved=None, training_only=False):
    """Held inputs first enter the process after both selectors have been fixed."""
    stage = "load"
    row = dict(status="ok", label="", train=[], fit_order=training_order(code), fits={}, jobs=[])
    try:
        app = p.example(code, raw)
        stage = "label"
        label = app.label()
        need(type(label) is str and label.strip() and re.fullmatch("[a-zA-Z0-9 -]{1,70}", label)
             and app.label() == label, "invalid label")
        row["label"] = label
        integrated = c.alternative(app, factory)
        stage = "training"
        train = row["train"] = inspect_train(app, integrated)
        models = {}
        for name in row["fit_order"]:
            stage = "fit/" + name
            previous = saved["fits"].get(name) if saved else None
            model, receipt = c.fit(app, factory, tuner, integrated, c.POLICIES[name],
                                   clock=clock, saved=previous,
                                   inspect=lambda items: inspect_samples(train, items))
            c.validate(receipt, [None if name == "Tuned" else job["shape"] for job in train])
            models[name] = model
            row["fits"][name] = receipt
        if training_only:
            return row
        methods = dict(Reference=app.direct, Integrated=integrated,
                       **{name: model.apply for name, model in models.items()})
        seen = {x["input"] for x in train}
        for i, (seed, profile) in enumerate(SAMPLES):
            stage = f"held/{i}"

            def progress(suffix):
                nonlocal stage
                stage = f"held/{i}/{suffix}"

            job = held(app, seed, profile, methods, models, schedule(code, seed, profile),
                       seen, progress, clock, full=bool(saved and saved["status"] == "failed"))
            row["jobs"].append(job)
    except (Exception, SystemExit) as exc:
        reason = str(exc) if type(exc) is p.Problem else type(exc).__name__
        if not re.fullmatch("[a-zA-Z0-9 _-]{1,80}", reason):
            reason = "Exception"
        row.update(status="failed", stage=stage, reason=reason)
    return row


def logical(row):
    return dict(row, jobs=[dict(job, ns=[]) for job in row["jobs"]])


def replay(code, saved, raw, factory, tuner):
    actual = attempt(code, raw, factory, tuner, saved=saved)
    need(p.wire(actual) == p.wire(logical(saved)), "different replay for " + code)
