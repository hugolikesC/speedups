"""Register the public Markdown corpus, measure a build, verify evidence or replay."""
import argparse
from io import BytesIO
import os
from pathlib import Path
import platform
import py_compile
import re
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus
from corpus import ROOT, need, wire, digest
import links
import protocol as p


def runtime():
    need(sys.implementation.name == "cpython" and not sys.flags.optimize and
         getattr(sys, "_is_gil_enabled", lambda: True)() and
         all(sysconfig.get_config_var(k) in (0, "0", None) for k in ("Py_DEBUG", "Py_GIL_DISABLED")),
         "use regular GIL-enabled CPython")
    data = dict(python=platform.python_version(), implementation=platform.python_implementation(),
                os=platform.system(), machine=platform.machine(), hash_seed=str(p.SEED))
    p.version(data)
    return data


def stage_wheel(wheel, site, build):
    expected = p.package(build)
    need(wheel.name == expected["name"] and wheel.is_file() and wheel.stat().st_size < 1_000_000,
         "use the matching 0.21.0 native release wheel")
    raw = wheel.read_bytes()
    need(digest(raw) == expected["sha256"], "release archive differs")
    with ZipFile(BytesIO(raw)) as z:
        for member in z.namelist():
            if not member.startswith("speedups/"):
                continue
            filename = member.split("/", 1)[1]
            need(re.fullmatch("[A-Za-z0-9_.-]+", filename) and filename not in (".", ".."),
                 "invalid package path")
            path = site / "speedups" / filename
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("xb") as f:
                f.write(z.read(member))
    for filename, pin in expected["files"].items():
        path = site / "speedups" / filename
        need(digest(path.read_bytes()) == pin, "package module changed")
        if filename.endswith(".py"):
            py_compile.compile(str(path), doraise=True, dfile="speedups/"+filename,
                               invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        else:
            path.chmod(0o755)


def worker_reply(raw, answer, timed):
    line, sep, body = raw.partition(b"\n")
    match = re.fullmatch(rb"([0-9]{1,19}) (raised|shape|origin|ok)", line)
    if not sep or not match:
        return None, "worker", None
    ns, status = int(match[1]), match[2].decode("ascii")
    need(0 < ns < 2**63 if timed else ns == 0, "clock resolution or worker mode")
    if status != "ok":
        return ns, status, None
    return ns, "ok" if body == answer else "wrong", digest(body)


def observe(site, payload, method, expected, timed):
    path, pin = payload
    command = [sys.executable, "-B", "-S", "-P", str(ROOT / "worker.py"),
               str(site), method, str(path), pin, str(p.SEED), "measure" if timed else "replay"]
    env = dict(PATH=os.defpath, HOME=str(site.parent), TMPDIR=str(site.parent), LC_ALL="C",
               TZ="UTC", PYTHONHASHSEED=str(p.SEED))
    try:
        result = subprocess.run(command, cwd=site.parent, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    except subprocess.TimeoutExpired:
        return None, "timeout", None
    if result.returncode:
        return None, "worker", None
    return worker_reply(result.stdout, expected, timed)


def collect(lock, runtime, portable, call, progress=True):
    build = p.version(runtime)
    rows = []
    for step in p.schedule(build, portable):
        case = step["case"]
        ns, status, answer = call(case, step["method"])
        rows.append(dict(step, input=lock["audit"]["cases"][case]["input"],
                         ns=ns, status=status, answer=answer))
        if progress:
            if status != "ok":
                print("Failure", case, step["round"], step["method"], status, file=sys.stderr)
            if len(rows) % (2 * len(p.methods(portable))) == 0:
                print("Completed round", step["round"]+1, "of", p.rounds(portable),
                      file=sys.stderr, flush=True)
    return p.record(lock, runtime, portable, rows)


def execute(opts, lock, prior=None):
    rt = runtime()
    build = p.version(rt)
    if prior is not None:
        need(p.validate(prior, lock) == build, "replay with the matching Python minor")
    docs = corpus.documents(opts.tree, opts.repository)
    audit, answers = links.analyze(docs)
    need(wire(audit) == wire(lock["audit"]), "regenerated data differ")
    portable = opts.portable_only if prior is None else prior["portable_only"]
    with TemporaryDirectory(prefix="headings-") as temp:
        directory = Path(temp).resolve()
        site = directory / "site"
        stage_wheel(opts.wheel, site, build)
        payloads = {}
        for case in links.CASES:
            raw = wire(links.payload(docs, audit, case))
            path = directory / (case + ".json")
            path.write_bytes(raw)
            payloads[case] = path, digest(raw)
        del raw, docs

        def call(case, method):
            return observe(site, payloads[case], method, answers[case], prior is None)

        result = collect(lock, rt, portable, call)
    if prior is not None:
        for before, after in zip(prior["rows"], result["rows"], strict=True):
            need(dict(before, ns=after["ns"]) == after, "replayed outcome changed")
    else:
        p.validate(result, lock)
    need(p.registered() == lock, "source changed during execution")
    return result


def options(argv):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--register", action="store_true")
    mode.add_argument("--measure", action="store_true")
    mode.add_argument("--verify", type=Path, nargs="*", metavar="RECORD")
    mode.add_argument("--replay", type=Path, metavar="RECORD")
    source = cli.add_mutually_exclusive_group()
    source.add_argument("--repository", type=Path, help="existing local Git objects, default current directory")
    source.add_argument("--tree", type=Path, help="root of matching exported source tree")
    cli.add_argument("--wheel", type=Path, help="matching native 0.21.0 release archive")
    cli.add_argument("--out", type=Path, help="new measurement record")
    cli.add_argument("--portable-only", action="store_true", help="omit Bundled, use a five-arm schedule")
    args = cli.parse_args(argv)
    if (not __debug__ or bool(args.out) != args.measure or
            bool(args.wheel) != bool(args.measure or args.replay)):
        cli.error("enable assertions, use --wheel only for measurement and replay, --out for measurement")
    if args.portable_only and not args.measure:
        cli.error("--portable-only belongs with --measure")
    if args.verify is not None and (args.tree or args.repository or len(args.verify) > 2):
        cli.error("offline verification takes only zero, one or two raw records")
    dest = ROOT / "registration.json" if args.register else args.out
    if dest and (dest.exists() or dest.is_symlink() or not dest.parent.is_dir()):
        cli.error("use an unused output path in an existing directory")
    return args


def main(argv=None):
    opts = options(argv)
    if opts.register:
        audit, _ = links.analyze(corpus.documents(opts.tree, opts.repository))
        lock = p.registration(audit)
        p.save(ROOT / "registration.json", lock)
        print("Registered", audit["counts"])
        return
    lock = p.registered()
    if opts.verify is not None:
        data = [p.read(path) for path in opts.verify]
        if len(data) == 2:
            p.paired(data, lock)
        print("Verified registration", p.key(lock))
        for path, record in zip(opts.verify, data):
            p.validate(record, lock)
            failures = sum(row["status"] != "ok" for row in record["rows"])
            print("Verified", path.name, len(record["rows"]), "observations,", failures, "failures")
    elif opts.measure:
        p.save(opts.out, execute(opts, lock))
    else:
        execute(opts, lock, p.read(opts.replay))
        print("Replayed", opts.replay.name)


if __name__ == "__main__":
    main()
