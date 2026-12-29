"""Verify the read-only portable wheel demo in fresh interpreters, without clocks."""
import os
import sys

EXAMPLES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples")
LAUNCHER = os.path.join(EXAMPLES, "first_from_wheel.py")
EXPECTED = [
    "Shared labels 6 rows, 2 finish calls",
    "Sea Salt / Green Tea / Sea Salt / Green Tea / Sea Salt / Green Tea",
    "Unique labels 6 rows, 6 finish calls",
    "Sea Salt / Green Tea / Oat Milk / Rye Bread / Olive Oil / Dark Roast",
]


def need(condition, label):
    if not condition:
        raise ValueError(label)


def corrupted(example, path):
    """Substitute bad in-memory reads. The on-disk archive never changes."""
    from io import BytesIO
    with open(path, "rb") as file:
        data = file.read(example.SIZE + 1)
    need(len(data) == example.SIZE, "expected a complete release wheel")

    def flip(offset):
        return data[:offset] + bytes([data[offset] ^ 1]) + data[offset+1:]

    variants = (b"", data[:-1], data + b"\0", flip(0), flip(10), flip(len(data)//2))
    for changed in variants:
        example.open = lambda name, mode: BytesIO(changed)
        try:
            example.load_stages(path)
        except ValueError as exc:
            need("SHA-256" in str(exc), "different rejection reason")
        else:
            raise ValueError("damaged wheel accepted")
        finally:
            del example.open
        need("speedups" not in sys.modules, "imported before verification")
    return len(variants)


def probe(path, ordinary):
    sys.path.insert(0, EXAMPLES)
    try:
        import first_from_wheel as example
    finally:
        sys.path.pop(0)
    rejected = corrupted(example, path)
    before = list(sys.path)
    seen = set(sys.modules)
    compiled, executed, reads = [], [], []
    writes = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC
    prefix = path + os.sep

    def observe(event, args):
        if event == "open":
            name, _, flags = args
            need(not flags & writes, "observed a file write")
            if isinstance(name, str) and name == path:
                reads.append(name)
        elif event == "compile":
            name = args[1]
            if isinstance(name, str) and name.startswith(prefix):
                compiled.append(name[len(prefix):])
        elif event == "exec":
            name = args[0].co_filename
            if name.startswith(prefix):
                executed.append(name[len(prefix):])
        elif event in ("os.mkdir", "os.rename", "os.remove", "os.system", "subprocess.Popen",
                       "socket.connect", "socket.getaddrinfo"):
            raise ValueError("unexpected operation " + event)

    sys.addaudithook(observe)
    stages = example.load_stages(path, ordinary=ordinary)
    imports = sorted(set(sys.modules) - seen)
    need(sys.path == before, "search path left changed")
    for key in (path, os.path.join(path, "speedups")):
        need(key not in sys.path_importer_cache, "wheel finder left installed")
    need(stages.__module__ == "speedups.first", "different public API")
    need(sorted(k for k in imports if k.startswith("speedups")) == ["speedups", "speedups.first"],
         "unexpected package imports")
    for name, file in (("speedups", "__init__.py"), ("speedups.first", "first.py")):
        mod = sys.modules[name]
        need(mod.__file__ == os.path.join(path, "speedups", file) and mod.__package__ == "speedups",
             "wrong module location")
    try:
        example.load_stages(path)
    except RuntimeError:
        pass
    else:
        raise ValueError("accepted a previously loaded package")
    for count in (2, 48):
        rows = tuple(f"{i}|  item {i % count}  " for i in range(48))
        answer, calls = example.describe(stages, rows)
        need(type(answer) is tuple and answer == tuple(f"Item {i % count}" for i in range(48))
             and calls == count, "batch values, order or sharing")
    if sys.implementation.name == "cpython":
        need(len(executed) == 2 and len(reads) >= 1, "unexpected import events")
    print("ordinary" if ordinary else "selected", len(compiled), "compiles,", len(executed),
          "executions,", len(reads), "wheel opens including pin,", rejected, "rejections")
    print("New modules", ", ".join(imports))


def main(path):
    from subprocess import check_output, run
    python = [sys.executable, "-I", "-B", "-S", "-bb"]
    result = check_output([*python, LAUNCHER, path], text=True)
    need(result.splitlines() == EXPECTED, "unexpected launcher output")
    for mode in ("ordinary", "selected"):
        run([*python, os.path.abspath(__file__), path, mode], check=True)
    print("Portable wheel checks passed on Python", sys.version.split()[0])


if __name__ == "__main__":
    if len(sys.argv) == 2:
        main(os.path.abspath(sys.argv[1]))
    elif len(sys.argv) == 3 and sys.argv[2] in ("ordinary", "selected"):
        probe(os.path.abspath(sys.argv[1]), sys.argv[2] == "ordinary")
    else:
        raise SystemExit("Usage: python3 -I -B -S check_first_from_wheel.py WHEEL")
