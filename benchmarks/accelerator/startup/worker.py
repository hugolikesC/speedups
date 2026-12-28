"""Run exactly one method in a new interpreter. The driver owns the handshake."""
import sys
import time


def read(name):
    with open(name, encoding="utf8") as f:
        lines = f.read().splitlines()
    if task == "labels":
        return tuple(lines)
    return tuple(map(int, lines))


def labels(value):
    return " ".join(normalize("NFKC", value).casefold().split())


def plus_one(value):
    return value + 1


def hand(job):
    row, = job
    return (tuple(map(fn, row)),)


def replay_ticks(script):
    """Two samples, two methods. Follow the pinned tuner's four-round order."""
    elapsed, *durations = map(int, script.split(","))
    at = 0
    yield at
    for index in range(2):
        for row in range(4):
            first = (index + row) % 2
            for method in (first, 1-first):
                yield at
                at += durations[index*8 + method*4 + row]
                yield at
    yield elapsed


def report():
    # This runs only after the parent has stopped the process clock.
    from hashlib import sha256
    from importlib.util import cache_from_source
    import json
    import os
    import platform

    def mark(values):
        blob = json.dumps(values, ensure_ascii=True, separators=(",", ":")).encode("ascii")
        return sha256(blob).hexdigest()

    if arm in "MT":
        package = os.path.realpath("speedups")
        for name, mod in sys.modules.items():
            if name == "speedups" or name.startswith("speedups."):
                if os.path.dirname(os.path.realpath(mod.__file__)) != package:
                    raise ValueError("package drift")
                if os.path.isfile(cache_from_source(mod.__file__)) != (mode == "bytecode"):
                    raise ValueError("unexpected package bytecode")
    elif "speedups" in sys.modules:
        raise ValueError("direct imported package")
    if not (sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize
            and sys.implementation.name == "cpython" and getattr(sys, "_is_gil_enabled", lambda: True)()):
        raise ValueError("worker runtime")
    kind = str if task == "labels" else int
    if type(result) is not tuple or len(result) != len(items) or any(type(x) is not kind for x in result):
        raise ValueError("wrong answer type or length")
    receipt = None
    if arm == "T":
        if type(report_result) is not tuple or len(report_result) != 1:
            raise ValueError("wrong frame count")
        choice = selected.name_for(job)
        if selected.decisions != ((None, choice),):
            raise ValueError("unexpected grouping")
        if script != "measure" and next(ticks, None) is not None:
            raise ValueError("clock replay incomplete")
        receipt = dict(samples=[mark(j[0]) for j in samples], log=selected.timings,
                       elapsed=selected.elapsed_ns, choice=choice)
    record = dict(arm=arm, items=mark(items), reply=result, training=receipt,
                  imports=import_ns, read=read_ns, setup=ready-start, run=stop-ready)
    print(json.dumps([platform.python_version(), os.environ["PYTHONHASHSEED"], record],
                     ensure_ascii=True, separators=(",", ":")))


if __name__ == "__main__":
    arm, task, mode, held, train_a, train_b, script = sys.argv[1:]
    if task == "labels":
        from unicodedata import normalize
        fn = labels
    else:
        fn = plus_one
    clock = time.perf_counter_ns if script == "measure" else lambda: 0
    if arm == "T" and script != "measure":
        # Local to this single fresh child and only used for nonmeasurement.
        ticks = replay_ticks(script)
        time.perf_counter_ns = ticks.__next__
    import_ns = 0
    if arm == "M":
        before = clock()
        from speedups.first import map_once
        import_ns = clock() - before
    elif arm == "T":
        before = clock()
        from speedups.accelerator import Accelerator
        import_ns = clock() - before
    before = clock()
    items = read(held)
    read_ns = clock() - before
    if arm == "T":
        start = clock()
        streams = Accelerator().map(fn).streams(baseline=hand)
        samples = ((read(train_a),), (read(train_b),))
        selected = streams.tune(samples)
        ready = clock()
        job = (items,)
        report_result = selected(job)
        result = report_result[0]
        stop = clock()
    elif arm == "M":
        start = ready = clock()
        result = map_once(fn, items)
        stop = clock()
    elif arm in ("D", "C"):
        start = ready = clock()
        result = tuple(map(fn, items))
        stop = clock()
    else:
        raise ValueError("unknown method")
    sys.stdout.buffer.write(b"!")
    sys.stdout.buffer.flush()
    if sys.stdin.buffer.read(1) != b"+":
        raise ValueError("missing acknowledgment")
    report()
