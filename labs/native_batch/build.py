"""Explicit, temporary CPython build. Importing this file does not compile."""
import importlib.util
import os
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from time import perf_counter_ns


def build():
    """Compile and load the adjacent C source. Return (module, setup statistics)."""
    start = perf_counter_ns()
    if (sys.implementation.name != "cpython" or os.name != "posix"
            or not (3, 10) <= sys.version_info[:2] <= (3, 15)
            or sysconfig.get_config_var("Py_GIL_DISABLED") not in (None, False, "0")):
        raise RuntimeError("requires a GIL build of CPython 3.10-3.15 on POSIX")
    compiler = shlex.split(sysconfig.get_config_var("LDSHARED") or "")
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    includes = sorted({sysconfig.get_path(k) for k in ("include", "platinclude")})
    if not compiler or not suffix or not any((Path(i)/"Python.h").is_file() for i in includes):
        raise RuntimeError("install the Python development headers and a C compiler")
    source = Path(__file__).resolve().with_name("native_batch.c")
    with TemporaryDirectory(prefix="batch-") as temp:
        out = Path(temp).resolve()/("_native_batch"+suffix)
        flags = ["-std=c11", "-fPIC", "-O3", "-Wall", "-Wextra"]
        command = compiler + flags + ["-I"+p for p in includes] + [str(source), "-o", str(out)]
        env = dict(os.environ, TMPDIR=temp, TMP=temp, TEMP=temp, CCACHE_DISABLE="1")
        if sys.platform == "darwin" and not env.get("SDKROOT"):
            env["SDKROOT"] = subprocess.check_output(
                ["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True, cwd=temp, env=env
            ).strip()
        before = perf_counter_ns()
        subprocess.run(command, cwd=temp, env=env, check=True)
        compiled = perf_counter_ns()
        spec = importlib.util.spec_from_file_location("_native_batch", out)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        loaded = perf_counter_ns()
    return module, dict(total_ns=perf_counter_ns()-start, compiler_ns=compiled-before,
                        load_ns=loaded-compiled, compiler=Path(compiler[0]).name, flags=flags)
