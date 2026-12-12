"""Optional CPython preflight accelerator. No compilation on import."""
from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from shutil import which
from subprocess import check_output, run
import sys
import sysconfig
from tempfile import TemporaryDirectory

from guarded import GuardedMap, _eligible, _MAX_LEN


def build_type():
    """Build a strict GuardedMap subclass in a temporary folder."""
    if sys.implementation.name != "cpython" or sysconfig.get_config_var("Py_GIL_DISABLED"):
        raise RuntimeError("optional extension requires GIL-enabled CPython")
    cc = which("cc") or which("clang") or which("gcc")
    headers = Path(sysconfig.get_path("include"))
    if not cc or not (headers / "Python.h").is_file():
        raise RuntimeError("optional extension needs a C compiler and Python headers")
    flags = ["-shared", "-fPIC"]
    if sys.platform == "darwin":
        flags = ["-bundle", "-undefined", "dynamic_lookup"]
        if which("xcrun"):
            sdk = check_output(["xcrun", "--show-sdk-path"], text=True).strip()
            flags += ["-isysroot", sdk]
    source = Path(__file__).resolve().with_name("guard_keys.c")
    with TemporaryDirectory() as temp:
        path = Path(temp) / ("_guard_keys" + sysconfig.get_config_var("EXT_SUFFIX"))
        run([cc, "-O3", "-std=c11", "-Wall", "-Wextra", "-I", str(headers),
             *flags, str(source), "-o", str(path)], check=True)
        spec = spec_from_file_location("_guard_keys", path)
        mod = module_from_spec(spec)
        spec.loader.exec_module(mod)

    class TypedGuard(GuardedMap):
        _known_text = staticmethod(mod.known_text)

        @staticmethod
        def _validate(block, family):
            answer = mod.within(block, family, _MAX_LEN)
            return _eligible(block, family) if answer is None else answer

    return TypedGuard
