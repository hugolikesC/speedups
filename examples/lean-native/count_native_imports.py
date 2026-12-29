"""Compare the two launchers' module sets and audited events in fresh interpreters."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from shutil import which
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ORIGINAL = "c46ea7dad5b985dc9d9c44449faef2906be1fb097db36e9e9e8c55473823f060"
LEAN = HERE / "lean_native_from_wheel.py"
LEAN_SHA256 = "fa987e04872d4cd5e521f76c5c597a22dd3e0df76b50baff8d73989efb1afce9"

# No additional modules are imported by this probe until after observing the callback.
PROBE = r"""
import sys
script, release = sys.argv[1:]
tag = "3" + str(sys.version_info.minor)
path = release + "/speedups_lab-0.21.0-cp" + tag + "-cp" + tag + "-macosx_11_0_arm64.whl"
before = set(sys.modules)
modules = set()
events = dict.fromkeys(("read_open", "write_open", "fd_wrap", "compile", "exec", "import",
                        "os.mkdir", "os.rmdir", "os.remove"), 0)
active = True
def audit(event, args):
    if not active:
        return
    if event == "open":
        path, mode, flags = args
        event = "fd_wrap" if type(path) is int else "write_open" if flags & 3 else "read_open"
    if event in events:
        events[event] += 1
    if event.startswith(("socket.", "subprocess.", "os.system", "os.exec", "os.spawn")):
        raise AssertionError("external operation")

def exercise(api):
    labels = ("blue", "red") * 64
    records = tuple(f"{value}#{i}" for i, value in enumerate(labels))
    first = api.map_stages_bundled(lambda x: x.partition("#")[0], str.upper, records)
    second = api.map_bundled(str.upper, labels)
    modules.update(sys.modules)
    return first, second

sys.addaudithook(audit)
namespace = {"__name__": "_launcher", "__file__": script}
with open(script, "rb") as stream:
    exec(compile(stream.read(), "launcher.py", "exec"), namespace)
modules.update(sys.modules)
result = namespace["run_with_wheel"](path, exercise)
modules.update(sys.modules)
active = False
if result != (("BLUE", "RED")*64,)*2:
    raise AssertionError("wrong reply")
added = sorted(modules - before)
name = path.rpartition("/")[2]
pin = namespace["SHA256"][name] if "SHA256" in namespace else namespace["RELEASE"][name][0]
import json
print(json.dumps(dict(python=".".join(map(str, sys.version_info[:3])),
                      modules=added, events=events, wheel_sha256=pin), sort_keys=True))
"""


def capture(python, script, release):
    with TemporaryDirectory() as tmp:
        env = dict(PATH="/usr/bin:/bin", HOME=tmp, TMPDIR=tmp, LC_ALL="C")
        proc = run([python, "-I", "-B", "-S", "-c", PROBE, script, release], cwd=tmp,
                   env=env, stdout=PIPE, stderr=PIPE, timeout=60)
        if proc.returncode or proc.stderr:
            raise ValueError("loader probe failed or reported a warning")
        if any(Path(tmp).iterdir()):
            raise ValueError("worker left temporary files")
        return json.loads(proc.stdout)


def compare(python, original, release):
    executable = which(python)
    if executable is None:
        raise ValueError("requested Python interpreter is unavailable")
    python = str(Path(executable).absolute())
    old = capture(python, original, release)
    new = capture(python, LEAN, release)
    if old["python"] != new["python"] or old["wheel_sha256"] != new["wheel_sha256"]:
        raise ValueError("different builds or wheel inputs")
    return dict(python=old["python"], original=old, lean=new)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("release", type=Path)
    cli.add_argument("--original", type=Path, default=HERE.parent / "native_from_wheel.py")
    cli.add_argument("--python", nargs="+", default=[sys.executable])
    cli.add_argument("--out", type=Path, metavar="NEW")
    args = cli.parse_args()
    if sha256(args.original.read_bytes()).hexdigest() != ORIGINAL:
        cli.error("wrong original loader")
    if sha256(LEAN.read_bytes()).hexdigest() != LEAN_SHA256:
        cli.error("wrong alternate loader")
    pairs = [compare(python, args.original.resolve(), args.release.resolve()) for python in args.python]
    record = dict(original_sha256=ORIGINAL, lean_sha256=sha256(LEAN.read_bytes()).hexdigest(),
                  probe_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), pairs=pairs)
    if args.out:
        with args.out.open("x", encoding="ascii") as dest:
            json.dump(record, dest, indent=2, sort_keys=True)
            dest.write("\n")
    print("Python | added modules | read opens | write opens | import events | exec events")
    for pair in pairs:
        old, new = pair["original"], pair["lean"]
        print(pair["python"], f"{len(old['modules'])} → {len(new['modules'])}",
              *(f"{old['events'][e]} → {new['events'][e]}"
                for e in ("read_open", "write_open", "import", "exec")), sep=" | ")


if __name__ == "__main__":
    main()
