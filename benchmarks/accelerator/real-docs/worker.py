"""One complete in-memory call. The parent owns source preparation and comparison."""
import gc
from hashlib import sha256
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import workload


def shape(reply, n):
    if type(reply) is not tuple or len(reply) != n:
        return False
    for result in reply:
        if (type(result) is not tuple or len(result) != 2 or type(result[0]) is not str or
                type(result[1]) is not tuple):
            return False
        for h in result[1]:
            if (type(h) is not tuple or len(h) != 2 or type(h[0]) is not int or
                    not 1 <= h[0] <= 6 or type(h[1]) is not str):
                return False
    return True


def origin(method, site):
    if method not in ("Portable", "Bundled"):
        return not any(m == "speedups" or m.startswith("speedups.") for m in sys.modules)
    if "speedups._native_build" in sys.modules:
        return False
    names = {"speedups": "__init__.py", "speedups.first": "first.py"}
    for key, filename in names.items():
        mod = sys.modules.get(key)
        if (mod is None or mod.__file__ != os.path.join(site, "speedups", filename) or
                not os.path.isfile(mod.__spec__.cached)):
            return False
    extension = sys.modules.get("speedups._fused")
    if method == "Portable":
        return extension is None
    binary = "_fused." + sys.implementation.cache_tag + "-darwin.so"
    return extension is not None and extension.__file__ == os.path.join(site, "speedups", binary)


def once(method, events, pages, tick, operation=workload.run):
    start = tick() if tick else 0
    try:
        reply = operation(method, events, pages)
    except (Exception, SystemExit):
        return (tick()-start if tick else 0), "raised", None
    elapsed = tick()-start if tick else 0
    if not shape(reply, len(events)):
        return elapsed, "shape", None
    return elapsed, "ok", reply


def main():
    site, method, path, pin, seed, mode = sys.argv[1:]
    if (sys.flags.ignore_environment or not sys.flags.safe_path or
            os.environ.get("PYTHONHASHSEED") != seed or not gc.isenabled() or
            sys.flags.optimize or not sys.flags.no_site or not sys.dont_write_bytecode):
        raise ValueError("worker settings")
    sys.path.insert(0, site)
    with open(path, "rb") as f:
        raw = f.read()
    if sha256(raw).hexdigest() != pin:
        raise ValueError("changed payload")
    rows, pages = json.loads(raw)
    events = tuple(map(tuple, rows))
    del raw, rows
    if "speedups" in sys.modules:
        raise ValueError("premature package import")
    if mode == "measure":
        from time import perf_counter_ns as tick
    elif mode == "replay":
        tick = None
    else:
        raise ValueError("worker mode")
    gc.collect()
    ns, status, answer = once(method, events, pages, tick)
    if status == "ok" and not origin(method, site):
        status, answer = "origin", None
    result = f"{ns} {status}\n".encode("ascii")
    if status == "ok":
        result += json.dumps(answer, separators=(",", ":"), allow_nan=False).encode("ascii")
    sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
