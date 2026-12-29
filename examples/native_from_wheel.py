"""Run the two bundled helpers from a pinned local Speedups wheel.

python -I -B -S native_from_wheel.py WHEEL [both|stages|map]
python -I -B -S native_from_wheel.py direct [both|stages|map]
python -I -B -S native_from_wheel.py keys [both|stages|map]
"""
import sys

if __name__ == "__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise SystemExit("Run with Python -I -B -S.")

import os

SHA256 = {
    "speedups_lab-0.21.0-cp310-cp310-macosx_11_0_arm64.whl": "515343ee58dd0f48af71e5ab5f9b8d0007f89a57caa542b2526bc193c92cc0e5",
    "speedups_lab-0.21.0-cp311-cp311-macosx_11_0_arm64.whl": "5dbbfaa6e233b04d20b1982548680f42b40a358e6ef974607fc1c5de9024b61e",
    "speedups_lab-0.21.0-cp312-cp312-macosx_11_0_arm64.whl": "0d7b4479a73f6262f09787c49e0e27644c5b3a94924511227c1667404d16c137",
    "speedups_lab-0.21.0-cp313-cp313-macosx_11_0_arm64.whl": "583670f2abe81266d80e2cac27c6e6b6200644f070210766d1d34ad28d6da0d1",
    "speedups_lab-0.21.0-cp314-cp314-macosx_11_0_arm64.whl": "7240847be8d63c2198304f663d23f2d3a6f3d147a242bd00dcc1bb42082590e6",
    "speedups_lab-0.21.0-cp315-cp315-macosx_11_0_arm64.whl": "3454f99cbe2f9bbd77c5fb3dc876cf68c00a76c84d9e3303a98ae0b3dd1003b5",
    "speedups_lab-0.21.0-py3-none-any.whl": "ef7c85a3d6c196252608e3f56304a1bd568a17a106605e06528bdb75ad72550e",
}


class Refused(Exception):
    pass


def runtime():
    import sysconfig
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise Refused("Use a fresh interpreter with -I -B -S.")
    if (sys.implementation.name != "cpython" or sys.version_info[:2] not in
            [(3, minor) for minor in range(10, 16)] or sys.version_info.releaselevel != "final"
            or sys.platform != "darwin" or os.uname().machine != "arm64"
            or int(os.uname().release.split(".")[0]) < 20):
        raise Refused("Requires regular arm64 CPython 3.10 through 3.15 on macOS 11 or later.")
    tag = f"3{sys.version_info.minor}"
    if (sys.abiflags or not getattr(sys, "_is_gil_enabled", lambda: True)()
            or any(sysconfig.get_config_var(k) in (1, "1") for k in ("Py_GIL_DISABLED", "Py_DEBUG"))
            or sysconfig.get_config_var("EXT_SUFFIX") != f".cpython-{tag}-darwin.so"):
        raise Refused("Unsupported ABI, debug build or free-threaded build.")
    if any(n == "speedups" or n.startswith("speedups.") for n in sys.modules):
        raise Refused("Speedups already loaded. Start a fresh interpreter.")
    return tag


def verified(path, tag):
    """Read one bounded snapshot. Parse that very same snapshot only after verification."""
    import stat
    from hashlib import sha256
    name = os.path.basename(path)
    if name not in SHA256:
        raise Refused("Unknown wheel filename.")
    if name.endswith("-py3-none-any.whl"):
        raise Refused("The portable wheel has no bundled native helpers.")
    expected = f"speedups_lab-0.21.0-cp{tag}-cp{tag}-macosx_11_0_arm64.whl"
    if name != expected:
        raise Refused("This interpreter needs " + expected)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise Refused("Expected a regular local wheel file.")
        data = stream.read(200_001)
    if len(data) > 200_000 or sha256(data).hexdigest() != SHA256[name]:
        raise Refused("Wheel SHA-256 mismatch. Nothing loaded.")
    return data


def run_with_wheel(path, callback):
    """Run one trusted callback with the two public helpers and return its result after cleanup."""
    if not callable(callback):
        raise Refused("Supply a callable accepting speedups.first.")
    tag = runtime()
    data = verified(path, tag)
    from importlib.util import module_from_spec, spec_from_file_location
    from io import BytesIO
    from tempfile import TemporaryDirectory
    from zipfile import ZipFile
    members = {"speedups": "__init__.py", "speedups.first": "first.py",
               "speedups._fused": f"_fused.cpython-{tag}-darwin.so"}
    with TemporaryDirectory() as folder:
        try:
            with ZipFile(BytesIO(data)) as wheel:
                for name, leaf in members.items():
                    target = os.path.join(folder, leaf)
                    with open(target, "xb") as out:
                        out.write(wheel.read("speedups/" + leaf))
                    spec = spec_from_file_location(name, target)
                    module = module_from_spec(spec)
                    sys.modules[name] = module
                    spec.loader.exec_module(module)
                    if "." in name:
                        setattr(sys.modules["speedups"], name.split(".")[1], module)
            return callback(sys.modules["speedups.first"])
        finally:
            for name in reversed(members):
                sys.modules.pop(name, None)


def examples(jobs, method, api=None):
    from unicodedata import normalize

    def prepare(line):
        return line.partition("\t")[0]

    def finish(label):
        return " ".join(normalize("NFKC", label).casefold().split())

    results = {}
    for job in jobs:
        staged = job == "stages"
        labels = (f"  ＣＡＦＥ\u0301  Shelf   {i % 64} " for i in range(8192))
        items = tuple(f"{value}\tRecord {i}" for i, value in enumerate(labels)) if staged else tuple(labels)
        if method == "bundled":
            reply = (api.map_stages_bundled(prepare, finish, items) if staged
                     else api.map_bundled(finish, items))
        elif method == "direct":
            reply = tuple(map(finish, map(prepare, items) if staged else items))
        elif method == "keys":
            values = tuple(map(prepare, items)) if staged else items
            table = dict.fromkeys(values)
            for key in table:
                table[key] = finish(key)
            reply = tuple(map(table.__getitem__, values))
        else:
            raise Refused("Unknown method.")
        if (type(reply) is not tuple or len(reply) != 8192 or
                any(type(v) is not str or v != f"café shelf {i % 64}" for i, v in enumerate(reply))):
            raise Refused("Unexpected output.")
        results[job] = reply
    return results


def main(args):
    if args in (["--help"], ["-h"]):
        print(__doc__)
        return
    if len(args) not in (1, 2) or (len(args) == 2 and args[1] not in ("both", "map", "stages")):
        raise Refused(__doc__)
    jobs = ("stages", "map") if len(args) == 1 or args[1] == "both" else (args[1],)
    if args[0] in ("direct", "keys"):
        method = args[0]
        results = examples(jobs, method)
    else:
        method = "bundled"
        results = run_with_wheel(args[0], lambda api: examples(jobs, method, api))
    for job, result in results.items():
        print(method, job, len(result), "verified answers, first", repr(result[0]))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Refused as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit("Stopped without fallback. " + type(error).__name__) from None
