"""One process per installed-module operation. No scanner or re imported on startup."""
import gc
import marshal
import sys
from time import perf_counter_ns

MODULES = ("_refheadings", "_dlheadings", "_fastheadings")


def valid(reply, n):
    return type(reply) is tuple and len(reply) == n and all(
        type(page) is tuple and all(
            type(row) is tuple and len(row) == 2 and type(row[0]) is int and
            1 <= row[0] <= 6 and type(row[1]) is str for row in page
        ) for page in reply
    )


def origin(mod, site, name, native):
    tag = sys.implementation.cache_tag
    suffix = "." + tag + "-darwin.so" if native else ".py"
    path = site + "/" + name + suffix
    if mod.__file__ != path or mod.__spec__.origin != path:
        return False
    return native or mod.__spec__.cached == site + "/__pycache__/" + name + "." + tag + ".pyc"


def load(name, native):
    module = __import__(name)
    return module, module.batch if native else module.headings


def once(site, name, mode, pages, tick):
    first = mode == "First"
    native = name == "_fastheadings"
    if not first:
        module, scan = load(name, native)
    gc.collect()
    start = tick() if tick is not None else None
    if first:
        module, scan = load(name, native)
    output = scan(pages) if native else tuple(map(scan, pages))
    elapsed = None if tick is None else tick() - start
    loaded = "re" in sys.modules
    if loaded != (name == "_refheadings"):
        return "imports", elapsed, loaded, None
    if not origin(module, site, name, native) or any(other in sys.modules for other in MODULES if other != name):
        return "origin", elapsed, loaded, None
    if not valid(output, len(pages)):
        return "shape", elapsed, loaded, None
    if native and mode == "Probe":
        individual = tuple(map(module.headings, pages))
        if not valid(individual, len(pages)) or individual != output:
            return "scalar", elapsed, loaded, None
    return "ok", elapsed, loaded, output


def main():
    site, name, mode, operation = sys.argv[1:]
    if (name not in MODULES or mode not in ("First", "Prepared", "Probe") or
            operation not in ("measure", "replay") or mode == "Probe" and operation != "replay" or
            not sys.flags.no_site or not sys.flags.safe_path or sys.flags.ignore_environment or
            sys.flags.optimize or not sys.dont_write_bytecode or not gc.isenabled()):
        raise ValueError("worker settings")
    pages = marshal.load(sys.stdin.buffer)
    sys.path.insert(0, site)
    if any(m in sys.modules for m in ("re", *MODULES)):
        raise ValueError("early import")
    try:
        data = once(site, name, mode, pages, perf_counter_ns if operation == "measure" else None)
    except (Exception, SystemExit):
        data = ("raised", None, None, None)
    import json
    sys.stdout.buffer.write(json.dumps(data, ensure_ascii=False, separators=(",", ":"))
                            .encode("utf8", "surrogatepass"))


if __name__ == "__main__":
    main()
