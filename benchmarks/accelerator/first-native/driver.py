"""Freeze, measure or replay the first integer job on trusted local sources."""
import argparse
import gc
from importlib import import_module, util
from io import BytesIO
import os
from pathlib import Path
import platform
from subprocess import check_output
import sys
import sysconfig
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
from protocol import need, o, s


def source(arm, folder=None):
    """Read the seven required source files, verifying them before import."""
    if folder is not None:
        values = {name: (folder / name).read_bytes() for name in p.PACKAGE}
    else:
        paths = ["speedups/" + name for name in p.PACKAGE]
        env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="",
                   GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
        data = check_output(["git", "archive", "--format=tar", p.REVISIONS[arm], "--", *paths],
                            cwd=p.PANEL.parents[1], env=env)
        with tarfile.open(fileobj=BytesIO(data), mode="r:") as handle:
            values = {}
            for name, path in zip(p.PACKAGE, paths):
                item = handle.getmember(path)
                need(item.isfile(), "expected a regular package file")
                values[name] = handle.extractfile(item).read()
    hashes = {name: s.digest(value) for name, value in values.items()}
    need(s.fingerprint(hashes) == p.BUNDLES[arm], f"wrong package revision for {arm}")
    return values, hashes


def load_package(root, arm, values):
    name = "_first_" + arm
    need(name not in sys.modules, "package was already imported")
    folder = root / name
    folder.mkdir()
    for key, value in values.items():
        (folder / key).write_bytes(value)
    spec = util.spec_from_file_location(name, folder / "__init__.py")
    module = util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    for leaf in ("accelerator", "_integers", "_extensions", "fastprogram"):
        import_module(f"{name}.{leaf}")
    return module


def origins(root):
    for arm in p.REVISIONS:
        name = "_first_" + arm
        folder = root / name
        for key, module in tuple(sys.modules.items()):
            if key == name or key.startswith(name + "."):
                need(Path(module.__file__).parent == folder, "unexpected package origin")


def setup_call(fn, clock):
    if clock is None:
        return fn(), None
    start = clock()
    value = fn()
    elapsed = clock() - start
    need(p.duration(elapsed), "invalid setup interval")
    return value, elapsed


def configurations(root, sources, clock):
    packages = {arm: load_package(root, arm, sources[arm]) for arm in "NO"}
    origins(root)
    engines, costs = {}, {}
    for arm in "NO":
        package = packages[arm]
        binary, build = setup_call(lambda: package.fastprogram.build(root / arm), clock)
        engine, load = setup_call(
            lambda: package.accelerator.Accelerator.from_native(program_path=binary), clock)
        factory = engine._native.program
        need(callable(factory) and (callable(getattr(factory, "first", None)) == (arm == "N")),
             "unexpected native binding")
        engines[arm] = engine
        raw = binary.read_bytes()
        costs[arm] = dict(build=build, load=load, size=len(raw), sha256=s.digest(raw))
    engines["P"], costs["P"] = setup_call(packages["N"].accelerator.Accelerator, clock)
    origins(root)
    return engines, costs


def runtime():
    need(sys.implementation.name == "cpython" and gc.isenabled() and
         not sys.flags.ignore_environment and not sys.flags.bytes_warning and
         sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1") and
         getattr(sys, "_is_gil_enabled", lambda: True)(),
         "measure with regular GIL CPython 3.13 or 3.15, -B -S and automatic GC")
    host = dict(python=platform.python_version(), machine=platform.machine(),
                os=platform.system(), hash_seed=os.environ.get("PYTHONHASHSEED"))
    p.version(host)
    return host


def records(paths, lock):
    rows = [s.read(path) for path in paths]
    for row in rows:
        p.validate(row, lock)
    if len(rows) == 2:
        p.pair(rows, lock)
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = cli.add_mutually_exclusive_group(required=True)
    for action in ("freeze", "check", "measure"):
        mode.add_argument("--"+action, action="store_true")
    for action in ("verify", "replay"):
        mode.add_argument("--"+action, nargs="+", type=Path, metavar="FILE")
    cli.add_argument("--old-source", type=Path, help="v0.19.0 exported speedups directory")
    cli.add_argument("--new-source", type=Path, help="pinned new speedups directory")
    cli.add_argument("--out", type=Path, help="unused destination for a recording")
    cli.add_argument("--only", nargs="+", choices=o.CODES, metavar="CODE", help="subset for --check")
    args = cli.parse_args()
    if not __debug__ or not sys.dont_write_bytecode or not sys.flags.no_site:
        cli.error("use -B -S without -O")
    if bool(args.out) != args.measure or (args.only and not args.check):
        cli.error("--measure requires --out, --only is for --check")
    if args.out and (args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir()):
        cli.error("choose a fresh output file")
    if args.verify and (args.old_source or args.new_source):
        cli.error("--verify uses hashes and regenerated inputs only")
    host = runtime() if args.measure else None
    if not args.freeze:
        lock = p.locked(regenerate=bool(args.verify))
        previous = records(args.verify or args.replay or (), lock)
        if args.verify:
            for path in args.verify:
                print("Verified", path.name)
            return

    sources, packages = {}, {}
    for arm, folder in (("O", args.old_source), ("N", args.new_source)):
        sources[arm], packages[arm] = source(arm, folder)
    if args.freeze:
        s.save(p.HERE / "sources.json", p.manifest(packages, p.inputs(p.suite())))
        return
    need(packages == lock["packages"], "package source mismatch")
    clock = perf_counter_ns if args.measure else None
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        engines, setup = configurations(root, sources, clock)
        jobs = p.run(lock, engines, args.only or o.CODES, clock, previous)
        origins(root)
    if args.measure:
        record = dict(lock=s.fingerprint(lock), runtime=host, setup=setup, jobs=jobs)
        p.validate(record, lock)
        s.save(args.out, record)
    else:
        if not previous:
            need(not any(row["errors"] for row in jobs.values()), "failed control job")
        print("Replayed" if previous else "Checked", len(jobs), "job shapes without clocks")


if __name__ == "__main__":
    main()
