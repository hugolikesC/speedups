"""Build or load the optional native checked nested-query engine by explicit path."""
from __future__ import annotations

from importlib import machinery, util
from pathlib import Path
import sys
import sysconfig
from threading import RLock

__all__ = ["build", "load"]
_load_lock = RLock()


def _filename() -> str:
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sys.platform not in ("darwin", "linux")
            or sysconfig.get_config_var("Py_GIL_DISABLED") in (1, "1")):
        raise RuntimeError("requires regular GIL-enabled CPython 3.10+ on macOS or Linux")
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    if not suffix or suffix not in machinery.EXTENSION_SUFFIXES or not suffix.startswith(".cpython-"):
        raise RuntimeError("no platform-specific CPython extension suffix")
    return "_fastqueries" + suffix


def build(directory: str | Path) -> Path:
    """Compile the bundled source into a new or empty directory. Return its absolute path."""
    from importlib import resources
    import os
    import shlex
    import subprocess
    import tempfile

    name = _filename()
    root = Path(directory).resolve()
    root.mkdir(parents=True, exist_ok=True)
    if any(root.iterdir()):
        raise ValueError("choose an empty output directory")
    target = root / name

    includes = {sysconfig.get_path(k) for k in ("include", "platinclude")}
    if not any(p and (Path(p) / "Python.h").is_file() for p in includes):
        raise RuntimeError("missing Python.h for this interpreter")
    cc = shlex.split(os.environ.get("CC") or sysconfig.get_config_var("CC") or "cc")
    if not cc:
        raise RuntimeError("empty compiler command")
    flags = ["-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-Wall", "-Wextra"]
    flags.extend("-I" + p for p in sorted(filter(None, includes)))
    if sys.platform == "darwin":
        sdk = os.environ.get("SDKROOT") or subprocess.check_output(
            ["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True
        ).strip()
        flags.extend(["-isysroot", sdk, "-bundle", "-undefined", "dynamic_lookup"])
    else:
        flags.append("-shared")

    with tempfile.TemporaryDirectory(prefix="build-", dir=root) as stage:
        source = Path(stage) / "queries.c"
        source.write_bytes(resources.files(__package__).joinpath("queries.c").read_bytes())
        output = Path(stage) / name
        subprocess.run([*cc, *flags, str(source), "-o", str(output)], cwd=stage,
                       check=True, stdout=sys.stderr, env=dict(os.environ, TMPDIR=stage))
        # Link the completed binary without replacing a concurrently created file.
        os.link(output, target)
    return target


def load(path: str | Path):
    """Load a trusted extension file built for this interpreter and return its make function."""
    name = _filename()
    supplied = Path(path)
    if supplied.name != name:
        raise ValueError(f"expected a file named {name}")
    extension = supplied.resolve(strict=True)
    if extension.name != name or not extension.is_file():
        raise ValueError(f"expected a regular file named {name}")

    # Load the requested binary directly, independent of Python's module search path.
    fullname = __package__ + "._fastqueries"
    loader = machinery.ExtensionFileLoader(fullname, str(extension))
    spec = util.spec_from_file_location(fullname, extension, loader=loader)
    if spec is None:
        raise ImportError(f"cannot load {extension}")
    # Single-phase extensions may register themselves during module creation.
    # Keep this private load from replacing an existing package module.
    with _load_lock:
        missing = object()
        previous = sys.modules.get(fullname, missing)
        module = util.module_from_spec(spec)
        try:
            loader.exec_module(module)
        finally:
            if sys.modules.get(fullname) is module:
                if previous is missing:
                    del sys.modules[fullname]
                else:
                    sys.modules[fullname] = previous
    make = getattr(module, "make", None)
    if not callable(make):
        raise ImportError("extension has no callable make function")
    return make


if __name__ == "__main__":
    import argparse
    import subprocess

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        artifact = build(args.directory)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        parser.error(str(error))
    print(artifact)
