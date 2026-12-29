"""One isolated launch. Retain the complete answer until acknowledgment."""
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


def bundled(api):
    global imported, computed, snapshot
    imported = tick()
    result = api.map_stages_bundled(prepare, finish, items)
    computed = tick()
    # The launcher removes these modules before returning. Keep just origin evidence.
    core = sys.modules["speedups._fused"]
    snapshot = (sys.modules["speedups"].__file__, api.__file__, core.__file__, type(core.map_stages))
    return result


def report():
    import json
    import os
    from hashlib import sha256

    if not (sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and
            sys.flags.hash_randomization and sys.dont_write_bytecode and not sys.flags.optimize):
        raise RuntimeError("unexpected worker flags")
    if type(reply) is not tuple or len(reply) != len(items) or any(type(x) is not str for x in reply):
        raise RuntimeError("incomplete text reply")
    modules = sorted(k for k in sys.modules if k == "speedups" or k.startswith("speedups.") or
                     k in ("speedups_first", "speedups_blocks", "first_from_wheel",
                           "native_from_wheel", "lean_native_from_wheel"))
    for key in modules:
        module = sys.modules[key]
        if key.startswith("speedups.") or key == "speedups":
            if module.__loader__.archive != archive:
                raise RuntimeError("unexpected zip archive")
        elif module.__file__ != os.path.join(scripts, key+".py"):
            raise RuntimeError("unexpected launcher source")
    if method in ("Native", "LeanNative"):
        package, first, engine, kind = snapshot
        base = os.path.dirname(package)
        suffix = f"_fused.cpython-3{sys.version_info.minor}-darwin.so"
        expected = [os.path.join(base, name) for name in ("__init__.py", "first.py", suffix)]
        if ([package, first, engine] != expected or kind is not type(len)
                or os.path.lexists(base) or os.path.realpath(os.path.dirname(base)) != os.getcwd()):
            raise RuntimeError("unexpected native origin or incomplete cleanup")
    row = dict(method=method, modules=modules, n=len(items), input=sha256(raw).hexdigest(),
               answer=sha256(repr(reply).encode("utf8")).hexdigest(), read=start-before,
               setup=imported-start, compute=computed-imported, cleanup=closed-computed,
               inner=closed-start)
    print(json.dumps([list(sys.version_info[:3]), row], separators=(",", ":")))


if __name__ == "__main__":
    sys.stdout.buffer.write(b"^")
    sys.stdout.buffer.flush()
    method, source, scripts, archive, native, mode = sys.argv[1:]
    tick = perf_counter_ns if mode == "measure" else lambda: 0
    before = tick()
    from unicodedata import normalize
    with open(source, "rb") as stream:
        raw = stream.read()
    items = tuple(raw.decode("utf8").splitlines())
    start = tick()
    if method == "Direct":
        imported = start
        reply = tuple(map(finish, map(prepare, items)))
        closed = computed = tick()
    elif method == "Keys":
        imported = start
        reply = keys(items)
        closed = computed = tick()
    elif method in ("Native", "LeanNative"):
        sys.path.insert(0, scripts)
        if method == "Native":
            from native_from_wheel import run_with_wheel
        else:
            from lean_native_from_wheel import run_with_wheel
        reply = run_with_wheel(native, bundled)
        closed = tick()
    else:
        sys.path.insert(0, scripts)
        if method == "File":
            from speedups_first import map_stages as transform
        elif method == "Blocks":
            from speedups_blocks import map_stages as transform
        elif method == "Zip":
            from first_from_wheel import load_stages
            transform = load_stages(archive)
        else:
            raise RuntimeError("unknown method")
        imported = tick()
        reply = transform(prepare, finish, items)
        closed = computed = tick()
    sys.stdout.buffer.write(b"!")
    sys.stdout.buffer.flush()
    if sys.stdin.buffer.read(1) != b"+":
        raise RuntimeError("missing acknowledgment")
    report()
