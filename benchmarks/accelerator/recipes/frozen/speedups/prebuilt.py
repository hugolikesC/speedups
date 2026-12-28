"""Load explicitly supplied, trusted native engines without importing build helpers."""

from _thread import RLock
from importlib import machinery, util
import os
import sys

__all__ = ["load_queries", "load_rows"]
_lock = RLock()


def _load(stem, path):
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sys.platform not in ("darwin", "linux") or "t" in getattr(sys, "abiflags", "")):
        raise RuntimeError("requires GIL-enabled CPython 3.10+ on macOS or Linux")
    suffixes = machinery.EXTENSION_SUFFIXES
    prefix = f".cpython-{sys.version_info.major}{sys.version_info.minor}"
    if not suffixes or not suffixes[0].startswith(prefix) or suffixes[0].startswith(prefix + "t"):
        raise RuntimeError("no regular platform-specific CPython extension suffix")
    filename = stem + suffixes[0]
    supplied = os.fspath(path)
    if not isinstance(supplied, str):
        raise TypeError("supply a string path or a text path-like object")
    if os.path.basename(supplied) != filename:
        raise ValueError(f"expected a file named {filename}")
    binary = os.path.realpath(supplied, strict=True)
    if os.path.basename(binary) != filename or not os.path.isfile(binary):
        raise ValueError(f"expected a regular file named {filename}")

    # Load from a path without adding the directory to the process import path.
    name = __package__ + "." + stem
    loader = machinery.ExtensionFileLoader(name, binary)
    spec = util.spec_from_file_location(name, binary, loader=loader)
    if spec is None:
        raise ImportError(f"cannot load {binary}")
    with _lock:
        missing = object()
        previous = sys.modules.get(name, missing)
        module = None
        try:
            module = util.module_from_spec(spec)
            loader.exec_module(module)
        finally:
            if module is not None and sys.modules.get(name) is module:
                if previous is missing:
                    del sys.modules[name]
                else:
                    sys.modules[name] = previous
    make = getattr(module, "make", None)
    if not callable(make):
        raise ImportError("extension has no callable make function")
    return make


def load_queries(path):
    """Return make(initial, count, compute) from a trusted fastqueries.build file."""
    return _load("_fastqueries", path)


def load_rows(path):
    """Return make(names) from a trusted fastrows.build file."""
    return _load("_fastrows", path)
