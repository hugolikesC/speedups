"""Optional checked loops for ordered reductions on GIL CPython."""

from . import _native_build

__all__ = ("build", "load")


def build(directory):
    """Compile the helpers into an empty directory with the current interpreter."""
    return _native_build.build(directory, "_editops", "editops.c")


def load(path):
    """Load a trusted binary for this interpreter. Pass the module to Edited."""
    return _native_build.load(path, "_editops")
