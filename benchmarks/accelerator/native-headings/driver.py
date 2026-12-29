"""Recheck inputs, build once, qualify, measure and replay the locked native batch."""
import argparse
import importlib.util
import json
import marshal
import os
from pathlib import Path
import platform
import py_compile
import subprocess
import sys
import sysconfig
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dataset as ds
import protocol as p


def runtime():
    build = "%d%d" % sys.version_info[:2]
    p.need(sys.implementation.name == "cpython" and build in p.BUILDS and
           not sysconfig.get_config_var("Py_GIL_DISABLED") and not sysconfig.get_config_var("Py_DEBUG")
           and getattr(sys, "_is_gil_enabled", lambda: True)() and not sys.flags.optimize and
           sysconfig.get_config_var("EXT_SUFFIX") == f".cpython-{build}-darwin.so",
           "use regular release CPython 3.13 or 3.15 on macOS")
    return build, dict(python=platform.python_version(), machine=platform.machine(),
                       os=platform.system(), gil=True, tag=sys.implementation.cache_tag)


def destination(path):
    p.need(path and not path.is_symlink(), "supply --modules PATH outside the study")
    dest = path.resolve()
    p.need(dest != p.ROOT and p.ROOT not in dest.parents, "modules must be outside this study")
    return dest


def inventory(site, build):
    expected = p.module_names(build)
    paths = list(site.rglob("*"))
    p.need(not any(path.is_symlink() for path in paths) and
           {path.relative_to(site).as_posix() for path in paths} == expected | {"__pycache__"},
           "unexpected module directory contents")
    files = {name: p.digest(p.blob(site / name)) for name in expected}
    p.check_modules(files, build)
    for arm in p.SOURCES:
        src = site / (p.MODULES[arm]+".py")
        cache = Path(importlib.util.cache_from_source(str(src)))
        stamp = src.stat()
        head = importlib.util.MAGIC_NUMBER + bytes(4) + int(stamp.st_mtime).to_bytes(4, "little")
        p.need(cache.relative_to(site).as_posix() in files and
               p.blob(cache)[:16] == head + stamp.st_size.to_bytes(4, "little"), "invalid bytecode cache")
    return files


def install(site, build, tick=None):
    p.need(not site.exists() or site.is_dir() and not any(site.iterdir()), "use fresh empty --modules")
    cmd = [sys.executable, "-IBS", str(p.ROOT / "build.py"), str(site)]
    started = tick() if tick else None
    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return ("deadline" if isinstance(exc, subprocess.TimeoutExpired) else "build",
                tick()-started if tick else None, {})
    elapsed = tick()-started if tick else None
    binary = site / (p.MODULES["Native"] + sysconfig.get_config_var("EXT_SUFFIX"))
    if result.returncode or result.stdout != os.fsencode(binary) + b"\n" or not binary.is_file():
        return "build", elapsed, {}
    try:
        for arm, prior in p.SOURCES.items():
            src = site / (p.MODULES[arm] + ".py")
            with src.open("xb") as f:
                f.write(ds.previous(prior))
            os.utime(src, (1_700_000_000, 1_700_000_000))
            py_compile.compile(str(src), dfile=src.name, doraise=True, optimize=0,
                               invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        return "ok", elapsed, inventory(site, build)
    except (OSError, ValueError, py_compile.PyCompileError):
        return "installation", elapsed, {}


def invoke(site, job, expected, arm, mode, timed=False):
    pages, answers = job
    cmd = [sys.executable, "-B", "-S", "-P", str(p.ROOT / "worker.py"), str(site),
           p.MODULES[arm], mode, "measure" if timed else "replay"]
    try:
        child = subprocess.run(cmd, env={"PYTHONHASHSEED": str(p.SEED)}, input=marshal.dumps(pages),
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        if child.returncode or child.stderr:
            return "worker", None, None, None
        status, ns, loaded, output = json.loads(child.stdout.decode("utf8", "surrogatepass"))
    except subprocess.TimeoutExpired:
        return "timeout", None, None, None
    except (OSError, ValueError, TypeError):
        return "worker", None, None, None
    if status == "raised":
        return status, None, None, None
    if status in p.FAULTS:
        return status, ns, loaded, None
    if status != "ok":
        return "worker", None, None, None
    if output != answers:
        return "wrong", ns, loaded, p.key([p.digest(ds.encoded(page)) for page in output])
    return "ok", ns, loaded, expected


def result(arm, observation, **extra):
    status, ns, loaded, answer = observation
    return dict(extra, arm=arm, status=status, ns=ns, answer=answer, re_loaded=loaded)


def capture(lock, build, rt, probes, call):
    data = p.header(lock, build, rt, probes)
    data["rows"] = []
    failed = set()
    for n, panel, mode, arm in p.schedule(build):
        uid = panel, mode, arm
        obs = ("stopped", None, None, None) if uid in failed else call(panel, mode, arm)
        if obs[0] != "ok":
            failed.add(uid)
        data["rows"].append(result(arm, obs, round=n, panel=panel, mode=mode))
    return p.validate_run(data, lock, build, probes)


def exercise(args):
    build, rt = runtime()
    site = destination(args.modules)
    probe, replay = args.command == "probe", args.command == "replay"
    stage = "register" if probe else "probe"
    lock, jobs, probes, _ = p.archive(stage, None if probe else (args.tree, args.repository))
    base = p.header(lock, build, rt, probes)
    name = ("probe" if probe else "py")+build+".json"
    p.need(replay or not (p.ROOT / name).exists(), "record already exists")

    def call(panel, mode, arm):
        return invoke(site, jobs[panel], lock["panels"][panel]["answer"], arm, mode, args.command == "run")

    if probe:
        setup, elapsed, files = install(site, build, perf_counter_ns)
        rows = [result(a, call("Probe", "Probe", a)) for a in p.ARMS] if setup == "ok" else []
        data = p.validate_probe(dict(base, setup=setup, build_ns=elapsed, modules=files, rows=rows),
                                lock, build)
    else:
        expected = probes[p.BUILDS.index(build)]["modules"]
        if replay and args.rebuild:
            status, _, files = install(site, build)
            p.need(status == "ok", "untimed local rebuild failed")
            print("Local rebuild byte match", files == expected)
        else:
            files = inventory(site, build)
            p.need(files == expected, "different installed files")
        if replay:
            errors = []
            for panel in ("Probe", *p.PANELS):
                for mode in (("Probe",) if panel == "Probe" else p.MODES):
                    for arm in p.ARMS:
                        status, ns, _, _ = call(panel, mode, arm)
                        if status != "ok" or ns is not None:
                            errors.append((panel, mode, arm, status))
            p.need(not errors, "replay failed " + str(errors))
        else:
            data = capture(lock, build, rt, probes, call)
    if files:
        p.need(files == inventory(site, build), "module drift during run")
    current = p.archive(stage)
    p.need(p.wire((lock, probes)) == p.wire((current[0], current[2])), "source or qualification drift")
    if replay:
        print("Replayed qualifications and all 36 panel arms without readings on", build)
        return
    p.save(name, data)
    for row in data["rows"]:
        if row["status"] not in ("ok", "stopped"):
            print(row)
    if probe:
        p.need(p.qualified(data), "build or probe failed, no timing permitted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("register", "probe", "run", "verify", "replay"))
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--tree", type=Path)
    sources.add_argument("--repository", type=Path)
    parser.add_argument("--modules", type=Path)
    parser.add_argument("--rebuild", action="store_true", help="fresh source rebuild during replay only")
    parser.add_argument("--through", choices=("register", "probe", "run"), default="run")
    args = parser.parse_args()
    p.need(not args.rebuild or args.command == "replay", "--rebuild applies only to replay")
    if args.command == "register":
        lock, _ = p.registration((args.tree, args.repository))
        p.save("registration.json", lock)
        for name, x in lock["panels"].items():
            print(name, x["pages"], x["bytes"], x["headings"])
    elif args.command == "verify":
        _, _, probes, results = p.archive(args.through)
        p.need(all(map(p.qualified, probes)), "failed build or probes")
        print("Verified archive through", args.through)
        if results:
            print("Primary decision", p.decision(results))
    else:
        exercise(args)


if __name__ == "__main__":
    main()
