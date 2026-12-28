"""One fresh process serves one full job. Checks run after acknowledgment."""
import sys
from time import perf_counter_ns

ZONES = tuple(f"zone{i}" for i in range(8))


def clean(item):
    return " ".join(normalize("NFKC", item).casefold().split())


def score(item, read):
    return read(ZONES[item & 7]) + 95 * (item // 4000 + 1)


def post(cents):
    return cents + (cents + 5) // 10


def shipping(payload):
    initial, frames = payload
    rates, result = dict(initial), []
    for changes, items in frames:
        if changes:
            rates.update(changes)
        base = tuple(rates[z] for z in ZONES)
        result.append(tuple(((base[x % 8] + 95*(x//4000 + 1))*11+5)//10 for x in items))
    return tuple(result)


def decode(filename):
    with open(filename, "rb") as f:
        raw = f.read()
    if task == "labels":
        return raw, tuple(raw.decode("utf8").splitlines())
    values = tuple(map(int, raw.splitlines()))
    width = len(values) // 8
    initial = tuple((name, 199 + i*40) for i, name in enumerate(ZONES))
    frames = []
    for j in range(8):
        edits = ()
        if j:
            if mix == "unique":
                edits = tuple((name, rate + 3*j) for name, rate in initial)
            elif j % 2:
                edits = ((ZONES[j], initial[j][1] + 3*j),)
        frames.append((edits, values[j*width:(j+1)*width]))
    return raw, (initial, tuple(frames))


def report():
    loaded = sorted(n for n in sys.modules if n == "speedups" or n.startswith("speedups."))
    heavy = sorted(n for n in ("typing", "pathlib") if n in sys.modules)
    from hashlib import sha256
    from importlib.util import cache_from_source
    import json
    import os

    def identity(obj):
        return sha256(repr(obj).encode("utf8")).hexdigest()

    if not (sys.flags.no_site and sys.flags.no_user_site and sys.dont_write_bytecode
            and not sys.flags.optimize and sys.implementation.name == "cpython"
            and getattr(sys, "_is_gil_enabled", lambda: True)()):
        raise ValueError("worker runtime")
    package = os.path.realpath(os.path.join(site, "speedups"))
    for name in loaded:
        path = os.path.realpath(sys.modules[name].__file__)
        if os.path.dirname(path) != package:
            raise ValueError("unexpected module origin")
        if path.endswith(".py") and not os.path.isfile(cache_from_source(path)):
            raise ValueError("missing package bytecode")
    if type(result) is not tuple:
        raise TypeError("reply container")
    if task == "labels":
        if len(result) != len(job) or any(type(x) is not str for x in result):
            raise ValueError("label output")
    else:
        if len(result) != 8:
            raise ValueError("missing shipping frames")
        for frame, (_, values) in zip(result, job[1]):
            if (type(frame) is not tuple or len(frame) != len(values)
                    or any(type(x) is not int for x in frame)):
                raise ValueError("shipping output")
        if arm in "NL" and not callable(engine._native.program.first):
            raise ValueError("missing native first job")
    artifact = None
    if arm == "L":
        if os.path.realpath(build) != str(binary.parent):
            raise ValueError("unexpected build location")
        data = binary.read_bytes()
        artifact = dict(size=len(data), sha256=sha256(data).hexdigest())
    observation = dict(arm=arm, file=sha256(raw).hexdigest(), job=identity(job), reply=identity(result),
                       modules=loaded, heavy=heavy, artifact=artifact, read=read_ns,
                       imports=imported-start, build=built-imported, bind=bound-built,
                       run=stop-bound, total=stop-start)
    print(json.dumps([list(sys.version_info[:3]), os.environ["PYTHONHASHSEED"], observation],
                     ensure_ascii=True, separators=(",", ":")))


if __name__ == "__main__":
    arm, task, mix, site, filename, build, mode = sys.argv[1:]
    sys.path.insert(0, site)
    if task == "labels":
        from unicodedata import normalize
    tick = perf_counter_ns if mode == "measure" else lambda: 0
    before = tick()
    raw, job = decode(filename)
    read_ns = tick() - before
    if arm in ("D", "C"):
        start = imported = built = bound = tick()
        result = tuple(map(clean, job)) if task == "labels" else shipping(job)
        stop = tick()
    elif task == "labels":
        start = tick()
        if arm == "N":
            from speedups.first import map_bundled as transform
        else:
            from speedups.first import map_once as transform
        imported = built = bound = tick()
        result = transform(clean, job)
        stop = tick()
    else:
        start = tick()
        from speedups.accelerator import Accelerator
        if arm == "L":
            from speedups import fastprogram
        imported = tick()
        if arm == "L":
            binary = fastprogram.build(build)
            built = tick()
            engine = Accelerator.from_native(program_path=binary)
        else:
            built = imported
            engine = Accelerator.from_bundled() if arm == "N" else Accelerator()
        bound = tick()
        result = engine.first_integers(score, post, job)
        stop = tick()
    sys.stdout.buffer.write(b"!")
    sys.stdout.buffer.flush()
    if sys.stdin.buffer.read(1) != b"+":
        raise ValueError("missing acknowledgment")
    report()
