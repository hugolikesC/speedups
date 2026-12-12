"""Build and load the optional CPython SSE backend without installing anything.

Use build(directory) to compile the local C source and load(path) to obtain
a parser class. Importing this module never compiles or loads native code.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import tempfile
import importlib.util
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig
from typing import Iterator

if __package__:
    from .sse import SSEEvent, SSELimitError, _event_filter
else:
    from sse import SSEEvent, SSELimitError, _event_filter


def build(directory: str | Path) -> Path:
    """Compile a local extension for this interpreter into a writable directory."""
    if sys.implementation.name != "cpython" or sys.platform == "win32":
        raise RuntimeError("the optional builder requires CPython on a Unix-like system")
    if sysconfig.get_config_var("Py_GIL_DISABLED"):
        raise RuntimeError("use the pure Python path on free-threaded CPython")
    folder = Path(directory).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).with_name("_sse_fast.c").resolve()
    output = folder / ("_sse_fast" + sysconfig.get_config_var("EXT_SUFFIX"))
    includes = {sysconfig.get_path("include"), sysconfig.get_path("platinclude")}
    compiler = shlex.split(sysconfig.get_config_var("CC") or "cc")
    flags = ["-std=c11", "-O3", "-fPIC", "-Wall", "-Wextra"]
    if sys.platform == "darwin":
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        flags += ["-isysroot", sdk, "-bundle", "-undefined", "dynamic_lookup"]
    else:
        flags.append("-shared")
    flags.extend("-I" + path for path in sorted(includes))
    subprocess.run([*compiler, *flags, str(source), "-o", str(output)], check=True)
    return output


def load(path: str | Path) -> type:
    """Load a trusted local build and return an SSEParser-compatible class."""
    spec = importlib.util.spec_from_file_location("_sse_fast", Path(path).resolve())
    if spec is None or spec.loader is None:
        raise ImportError("expected a compiled _sse_fast extension")
    kernel = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kernel)

    class NativeSSEParser:
        """CPython parser with batch and lazy single-event entry points."""

        __slots__ = ("_state", "_handle", "_last")

        def __init__(self, *, errors="strict", max_line_bytes=1 << 20,
                     max_event_bytes=8 << 20, max_data_lines=65536, events=None):
            if errors not in ("strict", "replace"):
                raise ValueError("errors must be 'strict' or 'replace'")
            limits = (max_line_bytes, max_event_bytes, max_data_lines)
            if any(type(x) is not int or x < 1 for x in limits):
                raise ValueError("all stream limits must be positive integers")
            self._handle = kernel.create(
                SSEEvent, SSELimitError, _event_filter(events), *(min(sys.maxsize, x) for x in limits),
                errors == "replace",
            )
            self._last = ("", None)
            self._state = "open"

        @property
        def last_event_id(self) -> str:
            return (kernel.metadata(self._handle) if self._handle else self._last)[0]

        @property
        def retry(self) -> int | None:
            return (kernel.metadata(self._handle) if self._handle else self._last)[1]

        def _release(self, state: str) -> None:
            self._state = state
            self._last = kernel.metadata(self._handle)
            self._handle = None

        def feed(self, chunk: bytes) -> list[SSEEvent]:
            if self._state != "open":
                raise RuntimeError("parser is closed, failed, or already being consumed")
            if not isinstance(chunk, bytes):
                raise TypeError("feed bytes, not text")
            self._state = "busy"
            try:
                result = kernel.push(self._handle, chunk)
            except BaseException:
                self._release("failed")
                raise
            self._state = "open"
            return result

        def iter_feed(self, chunk: bytes) -> Iterator[SSEEvent]:
            if self._state != "open":
                raise RuntimeError("parser is closed, failed, or already being consumed")
            if not isinstance(chunk, bytes):
                raise TypeError("feed bytes, not text")
            self._state = "busy"
            try:
                pos = 0
                while pos < len(chunk):
                    event, pos = kernel.push(self._handle, chunk, pos, True)
                    if event is not None:
                        yield event
            except BaseException:
                self._release("failed")
                raise
            self._state = "open"

        def finish(self) -> list[SSEEvent]:
            if self._state == "closed":
                return []
            if self._state != "open":
                raise RuntimeError("parser failed or is already being consumed")
            self._state = "busy"
            try:
                kernel.finish(self._handle)
            except BaseException:
                self._release("failed")
                raise
            self._release("closed")
            return []

    return NativeSSEParser


def options(parser: argparse.ArgumentParser) -> None:
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--native", action="store_true",
                        help="also build and run the optional CPython backend in a temporary directory")
    choice.add_argument("--extension", type=Path,
                        help="also load a trusted extension previously built with native.py")


@contextmanager
def optional(args):
    """Shared backend selection for verification and benchmarking."""
    if args.native:
        with tempfile.TemporaryDirectory(prefix="streaming-") as directory:
            yield load(build(directory))
    elif args.extension:
        yield load(args.extension)
    else:
        yield None


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", help="destination for the compiled extension")
    print(build(cli.parse_args().directory))
