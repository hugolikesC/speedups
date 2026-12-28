"""Build the local CPython module in an empty temporary directory."""
from contextlib import contextmanager
import importlib.util
from pathlib import Path
import shlex
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory


@contextmanager
def compiled():
    if (sys.implementation.name != "cpython" or sys.version_info[:2] < (3, 10) or
            not getattr(sys, "_is_gil_enabled", lambda: True)()):
        raise RuntimeError("use GIL CPython 3.10 or newer")
    if sys.platform == "darwin":
        link = ["-bundle", "-undefined", "dynamic_lookup"]
    elif sys.platform.startswith("linux"):
        link = ["-shared"]
    else:
        raise RuntimeError("this build command targets macOS and Linux")
    cc = shlex.split(sysconfig.get_config_var("CC") or "cc")
    source = Path(__file__).resolve().with_name("convergence.c")
    includes = sorted({"-I" + sysconfig.get_path(k) for k in ("include", "platinclude")})
    with TemporaryDirectory() as tmp:
        dst = Path(tmp) / ("_convergence" + sysconfig.get_config_var("EXT_SUFFIX"))
        subprocess.run([*cc, "-O3", "-std=c11", "-DNDEBUG", "-fPIC", "-Wall", "-Wextra",
                        *includes, *link, str(source), "-o", str(dst)], check=True)
        spec = importlib.util.spec_from_file_location("_convergence", dst)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield module
