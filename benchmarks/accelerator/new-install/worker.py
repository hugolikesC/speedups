"""One complete fresh local application launch. Emit diagnostics only after acknowledgment."""
import sys
from time import perf_counter_ns


def prepare(line):
    return line.partition("\t")[0]


def finish(value):
    return " ".join(normalize("NFKC", value).casefold().split())


def keys(items):
    values = tuple(map(prepare, items))
    table = dict.fromkeys(values)
    for value in table:
        table[value] = finish(value)
    return tuple(map(table.__getitem__, values))


def report():
    loaded = sorted(name for name in sys.modules if name == "speedups" or name.startswith("speedups."))
    from hashlib import sha256
    import json
    import os

    if not (sys.flags.no_user_site and not sys.flags.no_site and sys.dont_write_bytecode
            and not sys.flags.optimize and sys.prefix != sys.base_prefix
            and getattr(sys, "_is_gil_enabled", lambda: True)()):
        raise RuntimeError("unexpected interpreter")
    site = os.path.join(sys.prefix, "lib", f"python3.{sys.version_info.minor}", "site-packages")
    for name in loaded:
        if os.path.dirname(os.path.realpath(sys.modules[name].__file__)) != os.path.realpath(
                os.path.join(site, "speedups")):
            raise RuntimeError("unexpected package path")
    if type(reply) is not tuple or len(reply) != len(items) or any(type(v) is not str for v in reply):
        raise RuntimeError("incomplete text reply")
    row = dict(input=sha256(raw).hexdigest(), answer=sha256(repr(reply).encode("utf8")).hexdigest(),
               method=method, n=len(items), modules=loaded, read=read_ns, imports=imported-start,
               compute=stop-imported, inner=stop-start)
    print(json.dumps([list(sys.version_info[:3]), os.environ["PYTHONHASHSEED"], row],
                     separators=(",", ":")))


if __name__ == "__main__":
    sys.stdout.buffer.write(b"^")
    sys.stdout.buffer.flush()
    method, source, mode = sys.argv[1:]
    from unicodedata import normalize
    tick = perf_counter_ns if mode == "measure" else lambda: 0
    if "speedups" in sys.modules:
        raise RuntimeError("unexpected prior import")
    before = tick()
    with open(source, "rb") as stream:
        raw = stream.read()
    items = tuple(raw.decode("utf8").splitlines())
    read_ns = tick() - before
    if method in ("Bare", "Direct"):
        start = imported = tick()
        reply = tuple(map(finish, map(prepare, items)))
        stop = tick()
    elif method == "Keys":
        start = imported = tick()
        reply = keys(items)
        stop = tick()
    else:
        start = tick()
        if method == "Portable":
            from speedups.first import map_stages as transform
        elif method == "Bundled":
            from speedups.first import map_stages_bundled as transform
        else:
            raise RuntimeError("unknown method")
        imported = tick()
        reply = transform(prepare, finish, items)
        stop = tick()
    sys.stdout.buffer.write(b"!")
    sys.stdout.buffer.flush()
    if sys.stdin.buffer.read(1) != b"+":
        raise RuntimeError("missing acknowledgment")
    report()
