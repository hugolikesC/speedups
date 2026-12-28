"""Check against a trusted trial.py supplied as the first command-line argument."""

import importlib.util
import sys

import workloads


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def literal(payload):
    _, areas, initial, batches = payload
    current = list(initial)
    answers = []
    for batch in ((),) + batches:
        for i, record in batch:
            current[i] = record
        view = bytearray()
        for area in areas:
            enough = 0
            for i in area:
                available, closed = current[i]
                if not closed and available > 2:
                    enough += 1
            view.append(int(enough >= 8))
        answers.append(bytes(view))
    return tuple(answers)


def verify(target, payload):
    before = repr(payload)
    expected = literal(payload)
    results = []
    for method in (workloads.special, target.direct, target.strong, target.optimized):
        got = method(payload)
        require(type(got) is tuple and len(got) == len(expected), method.__name__)
        for k, (a, b) in enumerate(zip(got, expected)):
            require(type(a) is bytes and a == b, (method.__name__, k, a, b))
        results.append(got)
    require(all(result == expected for result in results), "changed previous reply")
    require(before == repr(payload), "changed payload")
    return expected


def valid_status(record):
    return (type(record) is tuple and len(record) == 2 and type(record[0]) is int
            and 0 <= record[0] <= 4 and type(record[1]) is bool)


def validate(payload):
    require(type(payload) is tuple and len(payload) == 4, "shape")
    kind, areas, initial, batches = payload
    require(type(kind) is str and kind == "log", "operation")
    require(all(type(x) is tuple for x in (areas, initial, batches)), "containers")
    require(len(repr(payload)) < 1 << 20, "payload too large")
    require(len(initial) == 64 and all(map(valid_status, initial)), "stations")
    require(len(areas) == 256, "grid size")
    for area in areas:
        require(type(area) is bytes and all(i < len(initial) for i in area), "area IDs")
        require(len(set(area)) == len(area), "repeated station in catchment")
    for batch in batches:
        require(type(batch) is tuple, "batch")
        for edit in batch:
            require(type(edit) is tuple and len(edit) == 2, "update")
            i, record = edit
            require(type(i) is int and 0 <= i < len(initial) and valid_status(record),
                    "updated station")


def generated(target):
    labels = workloads.label()
    require(type(labels) is tuple and len(labels) == 2 and labels[0] != labels[1], "labels")
    require(all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels),
            "label format")
    previous = {}
    for seed in (1, 2):
        jobs = workloads.cases(seed)
        require(type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse"), "keys")
        require(jobs["ordinary"][:3] == jobs["adverse"][:3], "different base map")
        for name, payload in jobs.items():
            validate(payload)
            require(previous.get(name) != payload, "seed variation")
            output = verify(target, payload)
            require(len(repr(output)) < 1 << 20, "output too large")
            require(len(output) == (25 if name == "ordinary" else 2), "snapshot count")
            print(seed, name, len(output), "snapshots of", len(output[0]), "areas")
        require(workloads.cases(seed) == jobs, "generation changed")
        previous = jobs


def edges(target):
    on, low, shut = (3, False), (2, False), (4, True)
    areas = (bytes(range(7)), bytes(range(8)), bytes(range(9)), b"")
    edits = (((7, on),), (), ((8, on), (0, low)), ((7, shut), (7, on)),
             ((0, on), (7, low), (8, shut)))
    job = "log", areas, (on,) * 7 + (low, shut), edits
    answers = verify(target, job)
    require(answers == tuple(map(bytes, ((0, 0, 0, 0), (0, 1, 1, 0), (0, 1, 1, 0),
                                      (0, 0, 1, 0), (0, 0, 1, 0), (0, 0, 0, 0)))),
            "seven/eight boundary")
    verify(target, ("log", (), (), ((), ())))
    verify(target, ("log", (b"", b""), (), ()))
    verify(target, ("log", (bytes(range(248, 256)), bytes(range(1, 256))),
                    (low,) * 248 + (on,) * 8, (((255, shut),), ((255, on),))))
    # Event windows may have duplicates even though map areas never do.
    verify(target, ("log", (bytes(7), bytes(8), b"\x01" * 255), (on, shut),
                    (((0, low), (1, on)), ((0, on), (1, low)))))
    verify(target, ("log", (bytes(range(256)), b"\xff" * 300), (on,) * 256,
                    (((255, low),), (), ((255, on),))))


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("fixed_mixtures", sys.argv[1])
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    generated(trial)
    edges(trial)
    print("ok")
