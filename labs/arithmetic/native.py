"""Optional C11/GMP tests. All temporary compilation products stay local."""
from contextlib import contextmanager
import ctypes as ct
import os
from pathlib import Path
import shlex
from statistics import median
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


@contextmanager
def _compile():
    env = os.environ.copy()
    darwin = sys.platform == "darwin"
    if darwin and "SDKROOT" not in env:
        env["SDKROOT"] = subprocess.check_output(
            ["xcrun","--show-sdk-path"],text=True).strip()
    with tempfile.TemporaryDirectory(prefix="arith-") as folder:
        env["TMPDIR"] = folder
        env["CLANG_MODULE_CACHE_PATH"] = os.path.join(folder,"modules")
        library = os.path.join(folder,"arith.dylib" if darwin else "arith.so")
        args = shlex.split(env.get("CC","cc"))
        args += ["-std=c11","-O3","-Wall","-Wextra","-fPIC",
                 "-dynamiclib" if darwin else "-shared"]
        if env.get("GMP_INCLUDE"):
            args += ["-I",env["GMP_INCLUDE"]]
        args += [str(HERE/"native_probe.c"),"-o",library]
        if darwin and env.get("GMP_LIBRARY"):
            ct.CDLL(env["GMP_LIBRARY"],mode=ct.RTLD_GLOBAL)
            args += ["-undefined","dynamic_lookup"]
        else:
            args += [env.get("GMP_LIBRARY","-lgmp")]
        subprocess.run(args,check=True,env=env)
        lib=ct.CDLL(library)
        lib.arithmetic_check.argtypes = [ct.POINTER(ct.c_ulong)]
        lib.arithmetic_check.restype = ct.c_int
        lib.arithmetic_bench.argtypes = [
            ct.c_ulong,ct.c_ulong,ct.c_int,ct.c_int,ct.POINTER(ct.c_double),
            ct.POINTER(ct.c_ulong)]
        lib.arithmetic_bench.restype = ct.c_int
        lib.arithmetic_gmp_version.argtypes=[]
        lib.arithmetic_gmp_version.restype=ct.c_char_p
        yield lib


def check():
    """Check random signed inputs, powers of two, aliases and carry boundaries."""
    with _compile() as lib:
        stats=(ct.c_ulong*3)()
        if not lib.arithmetic_check(stats) or stats[0]!=stats[1]+stats[2]:
            raise ArithmeticError("native projection mismatch")
        return {"cases":stats[0],"ordinary":stats[1],"shortcut":stats[2],
                "gmp":lib.arithmetic_gmp_version().decode()}


def bench(quick=True):
    """Measure inside C with CPU times excluding compilation and data generation."""
    rows=[]
    trials = 5 if quick else 9
    n = 32768 if quick else 262144
    with _compile() as lib:
        for bits,keep,edge in [(1024,128,0),(n,128,0),(n,n//8,0),
                               (n,n//2,0),(n,n,0),(n,128,1),(n,128,2)]:
            times=(ct.c_double*(trials*3))()
            meta=(ct.c_ulong*4)()
            if not lib.arithmetic_bench(bits,keep,edge,trials,times,meta):
                raise ArithmeticError("invalid native fixture")
            label = f"GMP top {keep}" + ("", " near max", " boundary")[edge]
            for m,base in ((0,"full"),(2,"prefix")):
                rows.append({"name":label, "bits":bits, "kept":keep, "trials":trials,
                             "case":"vs "+base, "base_ns":median(times[m::3]),
                             "fast_ns":median(times[1::3]), "inputs":4,"shortcut":meta[0],
                             "ops_per_trial":[meta[1+m],meta[2]],
                             "gmp":lib.arithmetic_gmp_version().decode()})
    return rows
