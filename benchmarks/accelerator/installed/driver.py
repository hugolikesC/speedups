"""Freeze the study, record installed wheel observations, or check archived results."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
from select import select
from subprocess import DEVNULL, PIPE, Popen
import sys
import sysconfig
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import protocol as p
from protocol import mark, need, wire
import wheels

REVISION = "fe699a852e7959e249ee64af9e7ae0b2e352976e"
PACKAGE = "a0e6acd1fe837075e209eef9be4701b2c7710eea5f947fe3da9cfd7e6278b69b"
FILES = ("PLAN.md", "check.py", "driver.py", "protocol.py", "tables.py", "wheels.py", "worker.py")


def save(path, obj):
    raw = wire(dict(data=obj, sha256=mark(obj))) + b"\n"
    need(len(raw) < 3_900_000, "unexpected record size")
    with path.open("xb") as output:
        output.write(raw)
    print("Saved SHA-256", mark(obj))


def read(path):
    raw = path.read_bytes()
    obj = json.loads(raw)["data"]
    need(wire(dict(data=obj, sha256=mark(obj))) + b"\n" == raw, "noncanonical or changed record")
    return obj


def manifest(sources, artifacts):
    need(mark(sources) == PACKAGE and set(artifacts) == set(p.PYTHONS), "release inputs")
    for py in p.PYTHONS:
        wheel = artifacts[py]
        version = wheel["version"]
        need(set(wheel) == {"version", "filename", "sha256", "extension", "extension_sha256"}
             and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)
             and wheel["filename"] == f"speedups_lab-{version}-cp{py}-cp{py}-macosx_11_0_arm64.whl"
             and wheel["extension"] == f"speedups/_fused.cpython-{py}-darwin.so"
             and all(re.fullmatch("[0-9a-f]{64}", wheel[k]) for k in ("sha256", "extension_sha256")),
             "wheel description")
    files = {n: sha256((HERE/n).read_bytes()).hexdigest() for n in FILES}
    return dict(version=p.VERSION, revision=REVISION, files=files, package=sources,
                wheels=artifacts, seed=p.HASHSEED, cases=p.describe(), schedule=list(p.schedule()))


def freeze(package, paths):
    sources = wheels.package_hashes(package)
    binaries = {}
    for path, py in zip(paths, p.PYTHONS):
        content = wheels.inspect_wheel(path, py)
        need(content.pop("sources") == sources, "source or wheel mismatch")
        binaries[py] = content
    return manifest(sources, binaries)


def locked():
    pin = read(HERE / "sources.json")
    need(wire(pin) == wire(manifest(pin["package"], pin["wheels"])), "study files or inputs changed")
    return pin


def verify(pin, files):
    records = {}
    for path in files:
        record = read(path)
        py = p.validate(record, pin)
        need(py not in records, "duplicate interpreter")
        records[py] = record
    return records


def runtime(pin):
    py = f"3{sys.version_info.minor}"
    need(py in p.PYTHONS and sys.implementation.name == "cpython"
         and sys.version_info.releaselevel == "final" and sys.version_info.major == 3
         and sys.platform == "darwin" and platform.machine() == "arm64"
         and getattr(sys, "_is_gil_enabled", lambda: True)()
         and not any(sysconfig.get_config_var(name) in (1, "1")
                     for name in ("Py_GIL_DISABLED", "Py_DEBUG"))
         and not sys.abiflags and sys.flags.no_site and not sys.flags.optimize,
         "use regular GIL arm64 macOS CPython 3.13 or 3.15 with -I -B -S")
    return dict(py=py, python=platform.python_version(), macos=platform.mac_ver()[0],
                machine="arm64", seed=p.HASHSEED, wheel=pin["wheels"][py]["sha256"])


@contextmanager
def prepare(pin, py, wheel):
    fingerprint = wheels.inspect_wheel(wheel, py)
    need(fingerprint == dict(pin["wheels"][py], sources=pin["package"]), "different wheel")
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        python, site = wheels.install(root, wheel, fingerprint)
        worker = (HERE / "worker.py").read_bytes()
        need(sha256(worker).hexdigest() == pin["files"]["worker.py"], "different worker")
        (root / "worker.py").write_bytes(worker)
        for name, case in pin["cases"].items():
            for seed, expected in case["jobs"].items():
                blob = p.encode(p.values(name, int(seed)))
                need(sha256(blob).hexdigest() == expected["file"], "input generator drift")
                (root / f"{name}.{seed}").write_bytes(blob)
        yield root, python, site


def capture(work, spec, arm, *, measure):
    root, python, site = work
    name, seed = spec["case"], spec["seed"]
    kind, mix, _ = p.CASES[name]
    build = f"build-{seed}-{spec['row']}"
    if arm == "L":
        need(not (root / build).exists(), "reused build directory")
    argv = [python, "-s", "-S", "-B", "-X", "utf8", "worker.py", arm, kind, mix, site,
            f"{name}.{seed}", build, "measure" if measure else "check"]
    env = wheels.environment(root)
    clock = perf_counter_ns if measure else lambda: 0
    begin = clock()
    with Popen(argv, cwd=root, env=env, stdin=PIPE, stdout=PIPE, stderr=DEVNULL, bufsize=0) as child:
        try:
            if not select([child.stdout], [], [], 90)[0]:
                raise TimeoutError("worker reply")
            ready = child.stdout.read(1)
            elapsed = clock() - begin
            need(ready == b"!", f"missing worker reply for {name} arm {arm}")
            data, _ = child.communicate(b"+", timeout=90)
        except BaseException:
            child.kill()
            child.communicate()
            raise
    need(child.returncode == 0, f"worker checks failed for {name} arm {arm}")
    version, hashseed, obs = json.loads(data)
    need(version == list(sys.version_info[:3]) and hashseed == p.HASHSEED, "worker runtime")
    obs["process"] = elapsed
    return obs


def execute(work, pin, *, measure=False):
    blocks = []
    for spec in pin["schedule"]:
        observations = []
        for arm in spec["order"]:
            obs = capture(work, spec, arm, measure=measure)
            p.observation(pin, spec, arm, obs, measure=measure)
            observations.append(obs)
        blocks.append(dict(spec=spec, observations=observations))
        if measure and len(blocks) % (4 * len(p.CASES)) == 0:
            print("Completed main seed", spec["seed"], flush=True)
    return blocks


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", nargs=2, type=Path, metavar=("W313", "W315"))
    mode.add_argument("--verify", nargs="+", type=Path, metavar="RECORD")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--measure", action="store_true")
    mode.add_argument("--replay", type=Path, metavar="RECORD")
    cli.add_argument("--package", type=Path, help="pinned speedups directory for --freeze")
    cli.add_argument("--wheel", type=Path, metavar="FILE")
    cli.add_argument("--out", type=Path, metavar="NEW")
    args = cli.parse_args()
    if not __debug__ or not sys.dont_write_bytecode:
        cli.error("use -B without -O")
    if bool(args.wheel) != bool(args.measure or args.check or args.replay):
        cli.error("supply --wheel FILE only and always for execution")
    if args.package and not args.freeze:
        cli.error("--package requires --freeze")
    if bool(args.out) != args.measure or (args.out and (args.out.exists() or args.out.is_symlink()
                                                       or not args.out.parent.is_dir())):
        cli.error("--measure requires --out NEW")
    if args.freeze:
        package = args.package or HERE.parents[2] / "speedups"
        save(HERE / "sources.json", freeze(package, args.freeze))
        return
    pin = locked()
    if args.verify:
        records = verify(pin, args.verify)
        print("Verified CPython", *sorted(records))
        return
    env = runtime(pin)
    if args.replay:
        need(set(verify(pin, [args.replay])) == {env["py"]}, "wrong interpreter for replay")
    if args.check:
        # Use a different seed, never a preliminary observation of the measured jobs.
        pin = dict(pin, cases=p.describe((467,)), schedule=[
            dict(spec, seed=467) for spec in pin["schedule"]
            if spec["row"] == 0 and spec["seed"] == p.SEEDS[0]])
    with prepare(pin, env["py"], args.wheel) as work:
        blocks = execute(work, pin, measure=args.measure)
    if not args.measure:
        print("Checked", sum(len(b["observations"]) for b in blocks), "fresh replies without timings")
        return
    record = dict(runtime=env, lock=mark(pin), blocks=blocks)
    p.validate(record, locked())
    save(args.out, record)


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    except Exception as exc:
        raise SystemExit("Study stopped due to " + type(exc).__name__) from None
