"""Freeze, record or replay the first launches immediately after a local installation."""
import argparse
import gc
from importlib.util import cache_from_source
import json
import os
from pathlib import Path
import platform
import re
from select import select
from subprocess import DEVNULL, PIPE, Popen, run
import sys
import sysconfig
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need
import wheels


def diagnostic(exc):
    if type(exc) is ValueError and re.fullmatch(r"[a-zA-Z0-9 ,.\-]{1,200}", str(exc)):
        return str(exc)
    return type(exc).__name__


def freeze(paths, package, revision):
    target = p.HERE / "sources.json"
    need(not target.exists() and not target.is_symlink(), "registration already exists")
    hashes = wheels.package_hashes(package)
    artifacts = {}
    for py, path in zip(p.BUILDS, paths, strict=True):
        identity = wheels.inspect_wheel(path, py)
        need(identity.pop("sources") == hashes, "wheel and package disagree")
        artifacts[py] = identity
    p.write(target, p.manifest(revision, hashes, artifacts, p.register()))


def environment(folder):
    return dict(HOME=str(folder), TMPDIR=str(folder), LC_ALL="C", PATH="/usr/bin:/bin:/usr/sbin:/sbin",
                PYTHONHASHSEED=p.HASH_SEED, PIP_CONFIG_FILE=os.devnull, PIP_NO_INDEX="1")


def commands(root, wheel):
    venv = root / "app"
    python = venv / "bin" / "python"
    return python, {
        "venv": [sys.executable, "-I", "-B", "-m", "venv", "--without-pip", venv],
        "bootstrap": [python, "-I", "-m", "ensurepip", "--default-pip"],
        "install": [python, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check",
                    "--no-cache-dir", "--no-input", "install", "--no-index", "--no-deps",
                    "--compile", wheel],
    }


def setup(stage, command, root, env, clock):
    start = clock()
    proc = run(command, cwd=root, env=env, stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL, timeout=180)
    elapsed = clock() - start
    if proc.returncode:
        hint = {"venv": "check virtual environment support and disk space",
                "bootstrap": "check ensurepip and its local pip wheel",
                "install": "check the local wheel, interpreter tag and available space"}
        raise ValueError(f"{stage} failed, exit {proc.returncode}. {hint[stage]}")
    return elapsed


def capture(cmd, root, env, clock):
    start = clock()
    with Popen(cmd, cwd=root, env=env, stdin=PIPE, stdout=PIPE, stderr=DEVNULL, bufsize=0) as child:
        try:
            need(select([child.stdout], [], [], 90)[0], "startup timeout")
            early = child.stdout.read(1)
            startup = clock() - start
            need(early == b"^", "worker failed before startup signal")
            need(select([child.stdout], [], [], 90)[0], "answer timeout")
            ready = child.stdout.read(1)
            launch = clock() - start
            need(ready == b"!", "worker failed before returning the answer")
            data, _ = child.communicate(b"+", timeout=90)
        except BaseException:
            child.kill()
            child.communicate()
            raise
    need(child.returncode == 0, "worker runtime, package path or result check failed")
    version, seed, obs = json.loads(data)
    need(version == list(sys.version_info[:3]) and seed == p.HASH_SEED, "worker interpreter")
    obs.update(startup=startup, launch=launch)
    return obs


def inspect_install(root, pin, py, method):
    # No directory inspection, interpreter probe or package import before both replies.
    site = root / "app" / "lib" / f"python3.{sys.version_info.minor}" / "site-packages"
    need(site.is_dir(), "missing virtual environment")
    pip = list(site.glob("pip-*.dist-info"))
    package = site / "speedups"
    if method == "Bare":
        need(not pip and not (site/"pip").exists() and not package.exists(), "Bare contains packages")
        return None
    need(len(pip) == 1 and (site / "speedups_lab-0.21.0.dist-info").is_dir(),
         "missing installed metadata")
    wheels.check_package(package, pin["package"])
    artifact = pin["wheels"][py]
    need(p.digest((site / artifact["extension"]).read_bytes()) == artifact["extension_sha256"],
         "installed extension differs")
    need(all(Path(cache_from_source(str(f))).is_file() for f in package.glob("*.py")),
         "missing package bytecode")
    return pip[0].name.removeprefix("pip-").removesuffix(".dist-info")


def arm(parent, wheel, pin, py, index, method, *, measure):
    clock = perf_counter_ns if measure else lambda: 0
    with TemporaryDirectory(dir=parent) as tmp:
        root = Path(tmp).resolve()
        env = environment(root)
        python, steps = commands(root, wheel)
        cmd = [python, "-s", "-B", "-X", "utf8", parent/"worker.py", method,
               parent/f"input-{index}", "measure" if measure else "replay"]
        times = {stage: 0 for stage in p.SETUP}
        for stage in p.SETUP if method != "Bare" else ("venv",):
            times[stage] = setup(stage, steps[stage], root, env, clock)
        first = capture(cmd, root, env, clock)
        second = capture(cmd, root, env, clock)
        pip = inspect_install(root, pin, py, method)
        result = dict(times, method=method, first=first, second=second, pip=pip)
        p.check_arm(pin["jobs"][index], method, result, measure=measure)
        return result


def execute(pin, py, path, *, measure):
    wheel = path.resolve(strict=True)
    expected = dict(pin["wheels"][py], sources=pin["package"])
    need(wheels.inspect_wheel(wheel, py) == expected, "different wheel")
    blocks = []
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        worker = (p.HERE / "worker.py").read_bytes()
        need(p.digest(worker) == pin["files"]["worker.py"], "worker changed")
        (root / "worker.py").write_bytes(worker)
        need(p.wire(p.register(root)) == p.wire(pin["jobs"]), "catalogue changed")
        for index, job in enumerate(pin["jobs"]):
            runs = []
            for method in job["orders"][py]:
                try:
                    runs.append(arm(root, wheel, pin, py, index, method, measure=measure))
                except Exception as exc:
                    reason = diagnostic(exc)
                    raise ValueError(f"Block {index+1}, {method}. {reason}") from None
            blocks.append(dict(job=index, runs=runs))
            print("Completed block", index+1, "of", len(pin["jobs"]), flush=True)
    need(p.digest(wheel.read_bytes()) == expected["sha256"] and p.locked() == pin,
         "wheel or source changed")
    return blocks


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", nargs=2, type=Path, metavar=("W313", "W315"))
    mode.add_argument("--measure", action="store_true")
    mode.add_argument("--verify", type=Path, nargs="+")
    mode.add_argument("--replay", type=Path)
    cli.add_argument("--package", type=Path)
    cli.add_argument("--revision", metavar="SHA")
    cli.add_argument("--wheel", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args(argv)
    if not sys.dont_write_bytecode or not __debug__:
        cli.error("use -B without -O")
    if bool(args.freeze) != bool(args.revision) or (args.package and not args.freeze):
        cli.error("use --freeze W313 W315 --revision SHA [--package DIR]")
    if bool(args.measure or args.replay) != bool(args.wheel):
        cli.error("supply --wheel only for measurement or replay")
    if bool(args.measure) != bool(args.out) or (args.out and (
            args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir())):
        cli.error("--measure requires --out NEW")
    if args.freeze:
        freeze(args.freeze, args.package or p.HERE.parents[2]/"speedups", args.revision)
        return
    pin = p.locked(regenerate=bool(args.verify))
    if args.verify:
        records = p.verify(pin, args.verify)
        print("Verified CPython", *sorted(records))
        return
    py = f"3{sys.version_info.minor}"
    need(py in p.BUILDS and sys.implementation.name == "cpython" and sys.platform == "darwin"
         and platform.machine() == "arm64" and sys.version_info.releaselevel == "final"
         and gc.isenabled() and not sys.abiflags and getattr(sys, "_is_gil_enabled", lambda: True)()
         and not any(sysconfig.get_config_var(k) in (1, "1") for k in ("Py_GIL_DISABLED", "Py_DEBUG")),
         "use regular arm64 macOS CPython 3.13 or 3.15")
    if args.replay:
        previous = p.verify(pin, [args.replay])
        need(set(previous) == {py}, "wrong interpreter for replay")
    blocks = execute(pin, py, args.wheel, measure=args.measure)
    if args.replay:
        for old, new in zip(previous[py]["blocks"], blocks, strict=True):
            for a, b in zip(old["runs"], new["runs"], strict=True):
                need(a["first"]["modules"] == b["first"]["modules"], "replayed modules differ")
        print("Replayed all 200 replies without study clocks")
        return
    record = dict(py=py, python=platform.python_version(), macos=platform.mac_ver()[0],
                  machine="arm64", wheel=pin["wheels"][py], lock=p.stamp(pin), blocks=blocks)
    p.validate(record, pin)
    p.write(args.out, record)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        reason = diagnostic(error)
        raise SystemExit("Study stopped. " + reason) from None
