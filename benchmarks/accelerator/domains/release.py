"""Read an explicitly pinned release and load only matching Python source in isolation."""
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

from methods import ensure

HERE = Path(__file__).resolve().parent
FILES = ("PLAN.md", "fixtures.py", "methods.py", "release.py", "trial.py", "tables.py", "check.py")


def wire(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def stamp(obj):
    return sha256(wire(obj)).hexdigest()


def save(path, record):
    raw = wire(dict(sha256=stamp(record), record=record)) + b"\n"
    with path.open("xb") as f:
        f.write(raw)
    print(path.name, stamp(record))


def read(path):
    data = path.read_bytes()
    wrapped = json.loads(data)
    obj = wrapped["record"]
    ensure(data == wire(dict(sha256=stamp(obj), record=obj)) + b"\n", "invalid record")
    return obj


def scripts():
    return {name: sha256((HERE/name).read_bytes()).hexdigest() for name in FILES}


def archive(revision):
    """No checkout, network fallback or extraction of archived paths."""
    ensure(re.fullmatch("[a-f0-9]{40}", revision), "expected a full commit ID")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_NO_REPLACE_OBJECTS="1",
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    result = subprocess.run(["git", "archive", "--format=tar", revision, "--", "speedups"],
                            env=env, cwd=HERE.parents[2], stdout=subprocess.PIPE, check=True)
    files = {}
    with tarfile.open(fileobj=BytesIO(result.stdout), mode="r:") as packed:
        for entry in packed:
            if re.fullmatch(r"speedups/[a-zA-Z_][a-zA-Z_0-9]*\.py", entry.name):
                name = entry.name.split("/")[1]
                ensure(entry.isfile() and name not in files, "expected one regular source file")
                files[name] = packed.extractfile(entry).read()
        ensure(packed.pax_headers.get("comment") == revision, "wrong archived commit")
    return files


def hashes(files):
    ensure({"__init__.py", "accelerator.py", "ranking.py", "_table.py"} <= files.keys(),
           "incomplete package")
    return {name: sha256(source).hexdigest() for name, source in files.items()}


def sources(revision, expected, directory):
    if directory is None:
        files = archive(revision)
    else:
        files = {p.name: p.read_bytes() for p in directory.glob("*.py")
                 if p.is_file() and not p.is_symlink() and
                 re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*\.py", p.name)}
    ensure(stamp(hashes(files)) == expected, "different package sources")
    return files


@contextmanager
def engine(files):
    """Fresh absolute local path with no bytecode cache or preloaded parent package."""
    label = "_domain_release"
    ensure(label not in sys.modules, "release is already loaded")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()/label
        folder.mkdir()
        for name, data in files.items():
            ensure(re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*\.py", name), "unexpected name")
            (folder/name).write_bytes(data)
        sys.path.insert(0, str(folder.parent))
        try:
            package = import_module(label+".accelerator")
            import_module(label+"._table")
            yield package.Accelerator
        finally:
            sys.path.pop(0)
            for name in list(sys.modules):
                if name == label or name.startswith(label+"."):
                    mod = sys.modules.pop(name)
                    ensure(Path(mod.__file__).resolve().parent == folder, "different package path")
