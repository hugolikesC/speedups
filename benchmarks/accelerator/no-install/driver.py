"""Register, record or check isolated launches with no wheel installation."""
import argparse
import json
from pathlib import Path
import platform
from select import select
from subprocess import DEVNULL, PIPE, Popen
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema as p
from schema import need


def wheel(pin, key, path):
    identity = pin["wheels"][key]
    need(path.name == identity["filename"] and path.is_file() and not path.is_symlink()
         and path.stat().st_size <= 200_000, "expected regular local release wheel")
    p.checked(path, identity["sha256"])
    return path.resolve(strict=True)


def capture(cmd, root, measure):
    env = dict(HOME=str(root), TMPDIR=str(root), LC_ALL="C", PATH="/usr/bin:/bin:/usr/sbin:/sbin")
    clock = perf_counter_ns if measure else lambda: 0
    start = clock()
    with Popen(cmd, cwd=root, env=env, stdin=PIPE, stdout=PIPE, stderr=DEVNULL, bufsize=0) as child:
        try:
            need(select([child.stdout], [], [], 90)[0], "startup timeout")
            early = child.stdout.read(1)
            startup = clock() - start
            need(early == b"^", "worker failed to start")
            need(select([child.stdout], [], [], 90)[0], "answer timeout")
            ready = child.stdout.read(1)
            launch = clock() - start
            need(ready == b"!", "worker failed before answer")
            data, _ = child.communicate(b"+", timeout=90)
        except BaseException:
            child.kill()
            child.communicate()
            raise
    need(child.returncode == 0, "worker origin, cleanup or result check failed")
    version, result = json.loads(data)
    need(version == list(sys.version_info[:3]) and not any(root.iterdir()), "worker or cleanup")
    return dict(result, startup=startup, launch=launch)


def execute(pin, py, pure, native, *, measure, smoke):
    need(not (measure and smoke), "cannot measure a smoke test")
    pure = wheel(pin, "pure", pure)
    native = wheel(pin, py, native)
    blocks = []
    jobs = pin["jobs"]
    if smoke:
        jobs = [job for job in jobs if job["n"] == 256][:2]
    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        worker = folder / "worker.py"
        worker.write_bytes(p.checked(p.HERE / worker.name, pin["files"][worker.name]))
        scripts = folder / "scripts"
        scripts.mkdir()
        for name, digest in pin["scripts"].items():
            src = p.ROOT / "examples" / name
            (scripts / src.name).write_bytes(p.checked(src, digest))
        p.materialize(dict(pin, jobs=jobs), folder)
        for i, job in enumerate(jobs):
            runs = []
            for method in job["orders"][py]:
                cmd = [sys.executable, "-I", "-B", "-S", "-X", "utf8", worker, method,
                       folder/f"input-{i}", scripts, pure, native, "measure" if measure else "replay"]
                try:
                    with TemporaryDirectory(dir=folder) as work:
                        row = capture(cmd, Path(work), measure)
                    p.observation(job, method, row, measure=measure)
                    runs.append(row)
                except Exception as exc:
                    reason = str(exc) if type(exc) is ValueError else type(exc).__name__
                    raise ValueError(f"Block {i+1}, {method}. {reason}") from None
            blocks.append(runs)
            print("Completed block", i+1, "of", len(jobs), flush=True)
        p.checked(worker, pin["files"][worker.name])
        for name, digest in pin["scripts"].items():
            p.checked(scripts / Path(name).name, digest)
    wheel(pin, "pure", pure)
    wheel(pin, py, native)
    need(p.locked() == pin, "source changed")
    return blocks


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", nargs=3, type=Path, metavar=("PURE", "W313", "W315"))
    mode.add_argument("--measure", action="store_true")
    mode.add_argument("--verify", type=Path, nargs="+")
    mode.add_argument("--replay", type=Path)
    mode.add_argument("--smoke", action="store_true")
    cli.add_argument("--pure", type=Path)
    cli.add_argument("--wheel", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if not sys.dont_write_bytecode or not __debug__:
        cli.error("use -B without -O")
    run = bool(args.measure or args.replay or args.smoke)
    if run != bool(args.pure) or run != bool(args.wheel):
        cli.error("supply --pure PURE --wheel NATIVE only for measure, smoke or replay")
    if bool(args.measure) != bool(args.out) or (args.out and (
            args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir())):
        cli.error("--measure requires --out NEW")
    if args.freeze:
        pin = p.manifest()
        for key, path in zip(("pure", *p.BUILDS), args.freeze, strict=True):
            wheel(pin, key, path)
        p.materialize(pin)
        p.write(p.HERE / "sources.json", pin)
        return
    pin = p.locked(regenerate=bool(args.verify))
    if args.verify:
        print("Verified CPython", *sorted(p.verify(pin, args.verify)))
        return
    py = f"3{sys.version_info.minor}"
    need(py in p.BUILDS and sys.implementation.name == "cpython" and sys.platform == "darwin"
         and platform.machine() == "arm64" and sys.version_info.releaselevel == "final"
         and not sys.abiflags and getattr(sys, "_is_gil_enabled", lambda: True)(),
         "use regular arm64 macOS CPython 3.13 or 3.15")
    if args.replay:
        need(set(p.verify(pin, [args.replay])) == {py}, "wrong interpreter for replay")
    blocks = execute(pin, py, args.pure, args.wheel, measure=args.measure, smoke=args.smoke)
    if args.measure:
        record = dict(py=py, python=platform.python_version(), macos=platform.mac_ver()[0],
                      machine="arm64", lock=p.stamp(pin), blocks=blocks)
        p.validate(record, pin)
        p.write(args.out, record)
    else:
        print("Checked", sum(map(len, blocks)), "fresh replies without study clocks")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        reason = str(error) if type(error) is ValueError else type(error).__name__
        raise SystemExit("Study stopped. " + reason) from None
