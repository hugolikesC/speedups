"""Register, measure approved entries, freeze one choice and check the archive."""
import argparse
import json
import marshal
from pathlib import Path
import platform
import subprocess
import sys
import sysconfig
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
import oracle


def runtime():
    build = "%d%d" % sys.version_info[:2]
    p.need(sys.implementation.name == "cpython" and build in p.BUILDS and
           not sysconfig.get_config_var("Py_GIL_DISABLED") and
           getattr(sys, "_is_gil_enabled", lambda: True)(), "use regular CPython 3.13 or 3.15")
    return build, dict(python=platform.python_version(), machine=platform.machine(),
                       os=platform.system(), gil=True)


def documents(args):
    p.need(args.tree or args.repository, "supply --tree SNAPSHOT or --repository LOCAL_CLONE")
    path = p.PRIOR / "corpus.py"
    src = p.blob(path)
    p.need(p.digest(src) == p.PRIOR_PINS["corpus.py"], "prior helper changed")
    env = {"__file__": str(path), "__name__": "pinned_corpus"}
    exec(compile(src, "<pinned_corpus>", "exec"), env)
    return env["documents"](tree=args.tree, repository=args.repository)


def prepare(stage, args, lock):
    if stage == "probe":
        pages = oracle.probes()
        expected = tuple(map(oracle.lines, pages))
        case = p.probe_case()
    else:
        names = p.manifests()[stage]
        pages, expected, case = p.panel(names, documents(args))
    p.need(p.wire(case) == p.wire(lock["cases"][stage]), "panel or oracle changed")
    return pages, [[list(h) for h in answers] for answers in expected]


def invoke(source, path, expected, signature, timed):
    cmd = [sys.executable, "-B", "-S", "-P", str(p.ROOT / "worker.py"),
           str(path), "measure" if timed else "replay"]
    try:
        result = subprocess.run(cmd, input=source, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env={"PYTHONHASHSEED": str(p.SEED)}, cwd=path.parent, timeout=5)
    except subprocess.TimeoutExpired:
        return "timeout", None, None
    except OSError:
        return "worker", None, None
    if result.returncode or result.stderr:
        return "worker", None, None
    try:
        status, ns, reply = json.loads(result.stdout.decode("utf8", "surrogatepass"))
    except (ValueError, TypeError):
        return "worker", None, None
    if status == "ok":
        if reply != expected:
            return "wrong", ns, p.fingerprint(reply)
        return "ok", ns, signature
    return (status, ns, None) if status in ("raised", "shape") else ("worker", None, None)


def capture(stage, build, rt, lock, probes, choice, run):
    data = p.header(stage, build, rt, lock, probes, choice)
    data["rows"] = []
    eligible, stopped = p.available(stage, probes), set()
    for n, arms in p.schedule(stage, build, choice and choice["winner"]):
        for arm in arms:
            if arm not in eligible or arm in stopped:
                status, ns, answer = ("stopped" if arm in stopped else "excluded"), None, None
            else:
                status, ns, answer = run(arm)
                if status != "ok":
                    stopped.add(arm)
            data["rows"].append(dict(round=n, arm=arm, status=status, ns=ns, answer=answer))
    return p.validate(data, stage, build, lock, probes, choice)


def exercise(args, stage, replay=False):
    build, rt = runtime()
    prior = {"probe": "register", "dev": "probe", "confirm": "select"}[stage]
    history = p.archive(prior)
    lock, probes, _, choice, _ = history
    p.header(stage, build, rt, lock, probes, choice)
    if stage == "confirm":
        p.need(choice["winner"], "no eligible finalist")
    name = stage + build + ".json"
    if not replay:
        p.need(not (p.ROOT / name).exists(), "record already exists")
    pages, expected = prepare(stage, args, lock)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp).resolve() / "pages"
        with path.open("wb") as f:
            marshal.dump(pages, f)

        def run(arm):
            raw = p.scanner(arm)
            pin = p.REFERENCE if arm == p.REF else lock["entries"][arm]["candidate.py"]
            p.need(p.digest(raw) == pin, "changed candidate")
            return invoke(raw, path, expected, lock["cases"][stage]["answer"],
                          not replay and stage != "probe")

        if replay:
            arms = next(p.schedule(stage, build, choice and choice["winner"]))[1]
            outcomes = {a: run(a)[0] for a in arms if a in p.available(stage, probes)}
            print("Untimed", stage, build, outcomes)
            p.need(all(s == "ok" for s in outcomes.values()), "replay failed")
            return
        rec = capture(stage, build, rt, lock, probes, choice, run)
    p.need(p.wire(p.archive(prior)) == p.wire(history), "source drift during run")
    p.save(name, rec)
    for row in rec["rows"]:
        if row["status"] in p.ERRORS:
            print(stage, build, row["round"], row["arm"], row["status"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = ("register", "probe", "dev", "select", "confirm", "verify", "replay")
    parser.add_argument("command", choices=commands)
    paths = parser.add_mutually_exclusive_group()
    paths.add_argument("--tree", type=Path)
    paths.add_argument("--repository", type=Path)
    parser.add_argument("--stage", choices=("probe", "dev", "confirm"), default="confirm",
                        help="panel for a no-clock replay")
    parser.add_argument("--through", choices=commands[:5], default="confirm",
                        help="last archived stage to verify")
    args = parser.parse_args()
    if args.command == "register":
        names = p.manifests()
        pages = documents(args)
        panels = {s: p.panel(files, pages)[2] for s, files in names.items()}
        data = p.registration(panels)
        p.save("registration.json", data)
        for s, panel in panels.items():
            print(s, {k: v for k, v in panel.items() if k != "rows"})
    elif args.command == "select":
        lock, probes, dev, _, _ = p.archive("dev")
        choice = p.select(lock, probes, dev)
        p.save("selection.json", choice)
        print("Frozen choice", choice["winner"])
    elif args.command == "verify":
        p.archive(args.through)
        print("Checked the immutable archive through", args.through)
    elif args.command == "replay":
        exercise(args, args.stage, True)
    else:
        exercise(args, args.command)


if __name__ == "__main__":
    main()
