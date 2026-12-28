"""Build or load an optional exact ordered top-k index for CPython."""
from __future__ import annotations

from pathlib import Path

from . import _native_build

__all__ = ["build", "load"]


def build(directory: str | Path) -> Path:
    """Compile in an empty directory and return the extension path."""
    return _native_build.build(directory, "_fasttop", "top.c")


def load(path: str | Path):
    """Load a trusted build. Return make(initial, k, mode='front', /).

    The returned factory accepts plain tuple scores and a positive k.
    Each object has apply(batch) with the same semantics as ranking.TopK.
    The two other modes, 'order' and 'rebuild', use different index policies.
    """
    module = _native_build.load(path, "_fasttop")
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
