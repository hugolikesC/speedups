"""Build the pinned standalone C files in isolated translation units."""
from contextlib import contextmanager
from hashlib import sha256
import importlib.util
from pathlib import Path
import re
import shlex
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory

FLAGS = ("-O3", "-std=c11", "-DNDEBUG", "-fPIC", "-Wall", "-Wextra")


def sha(data):
    return sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    if sha(data) != expected:
        raise ValueError("changed build source " + path.name)
    return data


@contextmanager
def compiled(root, frozen):
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10) or
            not getattr(sys, "_is_gil_enabled", lambda: True)()):
        raise RuntimeError("use GIL CPython 3.10 or newer")
    if sys.platform == "darwin":
        linker = ["-bundle", "-undefined", "dynamic_lookup"]
    elif sys.platform.startswith("linux"):
        linker = ["-shared"]
    else:
        raise RuntimeError("the local builder targets macOS and Linux")
    cc = shlex.split(sysconfig.get_config_var("CC") or "cc")
    paths = sorted({"-I" + sysconfig.get_path(k) for k in ("include", "platinclude")})
    version = subprocess.check_output([*cc, "--version"]).splitlines()[0]
    label = re.search(rb"(?:clang|gcc|cc)[^/]*?[0-9]+(?:\.[0-9]+)+", version.lower())
    info = dict(version=label[0].decode("ascii", "replace") if label else "other",
                banner_sha256=sha(version), flags=list(FLAGS))
    with TemporaryDirectory() as tmp:
        work = Path(tmp) / "next"
        work.mkdir()
        for name in ("bridge.c", "abi.h", "../convergence.c"):
            (work/name).write_bytes(pinned(root/name, frozen["common"][name]))
        sources = {"Plain4": (root/"control.c", frozen["common"]["control.c"])}
        for code, slot in frozen["kernels"].items():
            if slot["status"] != "candidate":
                continue
            if not re.fullmatch(r"[T-Z]|A[A-Z]", code):
                raise ValueError("invalid C entry")
            sources[code] = (root/"kernels"/code/"kernel.c", slot["sha256"])
        objects = []
        # Always compile in assignment order, even after reading sorted-key JSON.
        names = sorted(sources, key=lambda k: (k != "Plain4", len(k), k))
        for code in names:
            source = code + ".c"
            (work/source).write_bytes(pinned(*sources[code]))
            obj = code + ".o"
            subprocess.run([*cc, *FLAGS, "-Dkernel=next_kernel_" + code, "-include", "abi.h",
                            "-c", source, "-o", obj], cwd=work, check=True)
            objects.append(obj)
        (work/"registry.h").write_text("".join(f"REGISTER({m})\n" for m in names), encoding="ascii")
        subprocess.run([*cc, *FLAGS, *paths, "-c", "bridge.c", "-o", "bridge.o"],
                       cwd=work, check=True)
        path = work / ("_nextconvergence" + sysconfig.get_config_var("EXT_SUFFIX"))
        subprocess.run([*cc, *linker, "bridge.o", *objects, "-o", str(path)], cwd=work, check=True)
        spec = importlib.util.spec_from_file_location("_nextconvergence", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield module, info
