"""Optional C99 byte-plane backend. Loading a prebuilt library needs no compiler."""

from __future__ import annotations

import argparse
import ctypes
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .windows import Planes, _valid_u8
else:
    from windows import Planes, _valid_u8


def compiler():
    return shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")


def build(path, cc=None):
    """Compile the bundled C source to the specified output path."""
    cc = cc or compiler()
    if not cc:
        raise RuntimeError("Optional backend needs a C99 compiler")
    source = Path(__file__).resolve().with_name("windows_u8.c")
    target = Path(path).resolve()
    if source == target:
        raise ValueError("choose an output other than the C source")
    flags = ["-dynamiclib"] if sys.platform == "darwin" else ["-shared", "-fPIC"]
    if sys.platform == "darwin" and shutil.which("xcrun"):
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        if sdk:
            flags.extend(["-isysroot", sdk])
    subprocess.run([cc, "-O3", "-std=c99", "-Wall", "-Wextra", *flags,
                    str(source), "-o", str(target)], check=True)
    return target


class NativeU8:
    """Use a trusted, locally built copy of windows_u8.c."""
    def __init__(self, library):
        handle = ctypes.CDLL(str(Path(library).resolve()))
        self._library = handle
        self._methods = {"blocks": handle.win8_blocks, "direct": handle.win8_direct,
                         "separable": handle.win8_separable, "doubling": handle.win8_doubling}
        for fn in self._methods.values():
            fn.restype = ctypes.c_int
            fn.argtypes = [ctypes.c_char_p] + [ctypes.c_size_t] * 4 + [ctypes.c_void_p] * 2

    def apply(self, data: bytes, rows: int, cols: int, height: int, width: int,
              *, method: str = "blocks") -> Planes:
        """Compute valid windows. 'direct' selects the independent reference loop."""
        nr, nc = _valid_u8(data, rows, cols, height, width)
        if method not in self._methods:
            raise ValueError("method must be blocks, doubling, separable or direct")
        low = ctypes.create_string_buffer(nr * nc)
        high = ctypes.create_string_buffer(nr * nc)
        code = self._methods[method](bytes(data), rows, cols, height, width, low, high)
        if code == 2:
            raise MemoryError("native workspace allocation failed")
        if code:
            raise ValueError("native dimensions rejected")
        return Planes(nr, nc, low.raw, high.raw)


@contextmanager
def temporary_backend():
    """Compile once in a temporary directory on macOS/Linux."""
    with TemporaryDirectory() as folder:
        target = build(Path(folder) / "windows_u8.so")
        yield NativeU8(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", help="destination for the shared library")
    args = parser.parse_args()
    if Path(args.output).exists():
        parser.error("destination already exists, choose a new output path")
    build(args.output)
