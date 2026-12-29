"""Run only the frozen stress workload against the two pinned scanners and opt-in gate."""
import argparse
import json
import marshal
from pathlib import Path
import platform
import subprocess
import sys
import sysconfig

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p


def runtime():
    build = "%d%d" % sys.version_info[:2]
    p.need(sys.implementation.name == "cpython" and build in p.BUILDS and
           not sysconfig.get_config_var("Py_GIL_DISABLED") and
           getattr(sys, "_is_gil_enabled", lambda: True)(), "use regular CPython 3.13 or 3.15")
    return build, dict(python=platform.python_version(), machine=platform.machine(),
                       os=platform.system(), gil=True)


def invoke(source, panel, case, mode, arm, timed=False):
    text, expected = panel
    cmd = [sys.executable, "-B", "-S", "-P", str(p.ROOT / "worker.py")]
    try:
        child = subprocess.run(cmd, input=marshal.dumps((source, text, mode, timed)),
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5,
                               env={"PYTHONHASHSEED": str(p.SEED)})
    except subprocess.TimeoutExpired:
        return "timeout", None, None, None
    except OSError:
        return "worker", None, None, None
    if child.returncode or child.stderr:
        return "worker", None, None, None
    try:
        status, ns, loaded, reply = json.loads(child.stdout.decode("utf8", "surrogatepass"))
    except (ValueError, TypeError):
        return "worker", None, None, None
    if status == "raised":
        return status, None, None, None
    if loaded is not p.expects_re(mode, arm, case.get("route")):
        return "imports", ns, loaded, None
    if status in ("shape", "changed"):
        return status, ns, loaded, None
    if status != "ok":
        return "worker", None, None, None
    if reply != expected:
        return "wrong", ns, loaded, p.digest(p.encode_answer(reply))
    return "ok", ns, loaded, case["answer"]


def capture(lock, build, rt, probes, call):
    data = p.header(lock, build, rt, probes)
    data["rows"] = []
    failed = set()
    for code, mode, n, arm in p.schedule(build, not probes):
        uid = code, mode, arm
        if uid in failed:
            status, ns, loaded, answer = "stopped", None, None, None
        else:
            status, ns, loaded, answer = call(code, mode, arm)
            if status != "ok":
                failed.add(uid)
        data["rows"].append(dict(case=code, mode=mode, round=n, arm=arm, status=status,
                                 ns=ns, re_loaded=loaded, answer=answer))
    return p.validate(data, lock, build, probes)


def exercise(command):
    build, rt = runtime()
    name = ("probe" if command == "probe" else "py") + build + ".json"
    through = "register" if command == "probe" else "probe"
    lock, panels, sources, probes, _ = p.archive(through)
    p.header(lock, build, rt, probes)

    def call(code, mode, arm):
        return invoke(sources[arm], panels[code], lock["cases"][code], mode, arm, command == "run")

    if command == "replay":
        bad = []
        for probe in (True, False):
            for code, mode, n, arm in p.schedule(build, probe):
                if not n:
                    status, ns, _, _ = call(code, mode, arm)
                    if status != "ok" or ns is not None:
                        bad.append((code, mode, arm, status))
        p.need(not bad, "replay failures " + str(bad))
        print("Replayed three qualifications and 135 fresh case arms without readings on", build)
        return
    p.need(not (p.ROOT / name).exists(), "record exists")
    data = capture(lock, build, rt, probes, call)
    current = p.archive(through)
    p.need(p.wire((lock, probes)) == p.wire((current[0], current[3])), "source drift")
    p.save(name, data)
    bad = [r for r in data["rows"] if r["status"] in p.FAILURES]
    for r in bad:
        print(r["case"], r["mode"], r["round"], r["arm"], r["status"])
    p.need(command != "probe" or not bad, "failed qualification")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("register", "probe", "run", "verify", "replay"))
    parser.add_argument("--through", choices=("register", "probe", "run"), default="run")
    args = parser.parse_args()
    if args.command == "register":
        lock, _, _ = p.setup()
        p.save("registration.json", lock)
        for c in p.CASES:
            info = lock["cases"][c]
            print(c, info["repeats"], info["bytes"], info["headings"], info["route"])
    elif args.command == "verify":
        lock, _, _, probes, records = p.archive(args.through)
        if probes:
            p.need(all(r["status"] == "ok" for d in probes for r in d["rows"]), "failed probes")
        print("Verified stress archive through", args.through)
        if records:
            print("Secondary gate check", p.verdict(list(p.cells(records))))
    else:
        exercise(args.command)


if __name__ == "__main__":
    main()
