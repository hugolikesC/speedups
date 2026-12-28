"""Exact sources, explicit local archive, private runtime and canonical evidence."""
from contextlib import contextmanager
from hashlib import sha256
from importlib import import_module
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from types import ModuleType

HERE = Path(__file__).resolve().parent
COMMIT = "449b00615569122d9a5c7a6d6287177b04c6dc4d"
PACKAGE = "7ee9473208a965347cc45244425531f8d275c9a5dc81babe98f23ae0b3c1ef73"
PARENT = "a80bc9ebcbe7420b129698dd896dff56b78659014cbf64dc1f5cc91568b1837a"
RECIPES = "7757465c2c3f8d071e8d735d7b0c6a84b9ad01abbd951ef62f447dcd0f39fccc"
PREFIX = "benchmarks/accelerator/recipes/"
CODES = tuple((chr(64+i//26) if i >= 26 else "")+chr(65+i%26) for i in range(99))
FILES = ("PLAN.md", "pinned.py", "calibration.py", "experiment.py", "evidence.py",
         "driver.py", "tables.py", "check.py")


class Problem(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Problem(reason)


def wire(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def digest(data):
    return sha256(data).hexdigest()


def stamp(obj):
    return digest(wire(obj))


def read(path):
    raw = path.read_bytes()
    need(len(raw) < 3_800_000, "oversized evidence")
    obj = json.loads(raw)["data"]
    need(raw == wire(dict(data=obj, sha256=stamp(obj))) + b"\n", "different record")
    return obj


def save(path, obj):
    raw = wire(dict(data=obj, sha256=stamp(obj))) + b"\n"
    need(len(raw) < 3_800_000, "oversized evidence")
    with path.open("xb") as f:
        f.write(raw)
    print(path.name, stamp(obj), len(raw), "bytes")


def scripts():
    return {name: digest((HERE/name).read_bytes()) for name in FILES}


def archive(root):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_NO_REPLACE_OBJECTS="1",
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    command = ["git", "archive", "--format=tar", COMMIT, "--", "speedups",
               PREFIX+"sources.json", ":(glob)"+PREFIX+"*/example.py"]
    out = subprocess.run(command, env=env, cwd=root, stdout=subprocess.PIPE, check=True)
    files = {}
    with tarfile.open(fileobj=BytesIO(out.stdout), mode="r:") as packed:
        for entry in packed:
            name = entry.name
            if name.endswith((".py", "sources.json")):
                need(entry.isfile() and name not in files, "unexpected archive entry")
                files[name] = packed.extractfile(entry).read()
        need(packed.pax_headers.get("comment") == COMMIT, "different archived commit")
    return files


def hashes(files):
    return {name: digest(src) for name, src in files.items()}


def snapshot(source=None):
    """Read source bytes only. No recipe code runs until after checking both pins."""
    if source is None:
        raw = archive(HERE.parents[2])
    else:
        names = [PREFIX+"sources.json", *(PREFIX+c+"/example.py" for c in CODES)]
        names.extend("speedups/"+p.name for p in (source/"speedups").glob("*.py"))
        raw = {name: (source/name).read_bytes() for name in names}
    package = {key.split("/")[1]: body for key, body in raw.items()
               if re.fullmatch(r"speedups/\w+\.py", key)}
    examples = {code: raw[PREFIX+code+"/example.py"] for code in CODES}
    parent = json.loads(raw[PREFIX+"sources.json"])
    entries = hashes(examples)
    need(stamp(hashes(package)) == PACKAGE and parent["sha256"] == stamp(parent["data"]) == PARENT
         and parent["data"]["entries"] == entries and not parent["data"]["excluded"]
         and stamp(entries) == RECIPES, "different package or recipes")
    return package, examples


@contextmanager
def runtime(package):
    """A clean local source directory supports normal package imports in a recipe."""
    need(stamp(hashes(package)) == PACKAGE and "speedups" not in sys.modules, "wrong runtime")
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()/"speedups"
        root.mkdir()
        for name, body in package.items():
            (root/name).write_bytes(body)
        sys.path.insert(0, str(root.parent))
        try:
            factory = import_module("speedups.accelerator").Accelerator
            tune = import_module("speedups._tune")
            yield factory, tune.Tuned
        finally:
            sys.path.pop(0)
            for name in list(sys.modules):
                if name == "speedups" or name.startswith("speedups."):
                    obj = sys.modules.pop(name)
                    path = Path(obj.__file__).resolve()
                    need(path.parent == root and path.name in package, "runtime import drift")


def example(code, raw):
    name = "_selection_recipe_" + code
    app = ModuleType(name)
    app.__file__ = PREFIX+code+"/example.py"
    sys.modules[name] = app
    try:
        exec(compile(raw, app.__file__, "exec", dont_inherit=True), app.__dict__)
    finally:
        del sys.modules[name]
    return app
