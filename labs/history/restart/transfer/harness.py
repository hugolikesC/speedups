"""Run the same Git scan programs on three frozen, external histories."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent
TIPS = {
    "requests": "0e322af87745eff34caffe4df68456ebc20d9068",
    "flask": "c12a5d874c5a014495eb2db8a73f40037bc813ac",
    "pytest": "329d3712146e69c471be3e30883d54bdde2f76cb",
}
FILES = ("trial.py", "work.py", "snapshot.py", "oracle/reference.py", "once/batch.py",
         "store/store.py", "../incremental.py", "../git_history.py", "../strong/control.py")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def frozen():
    pins = json.loads((SOURCE / "sources.json").read_bytes())
    for f in FILES:
        require(digest(SOURCE / f) == pins[f], "original code changed in " + f)
    return {f: digest(HERE / f) for f in (
        "PLAN.md", "harness.py", "../rebuild.py", "../sources.json",
        *(f"{name}/{kind}" for name in TIPS for kind in
          ("revisions.txt", "inventory.json", "sources.json")))}


def copy(path, target):
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_bytes(path.read_bytes())


def stage(folder, name):
    """Place unchanged programs beside the alternative revision and inventory files."""
    child = Path(folder) / "restart"
    for f in (*FILES, "rebuild.py"):
        copy(SOURCE / f, child / f)
    copy(HERE / "PLAN.md", child / "PLAN.md")
    for f in ("revisions.txt", "inventory.json", "sources.json"):
        copy(HERE / name / f, child / f)
    ids = (child / "revisions.txt").read_text(encoding="ascii").splitlines()
    require(len(set(ids)) == len(ids) == 16 and ids[-1] == TIPS[name], "selected revisions")
    return child


def run(mode, objects, output):
    require(frozen() == json.loads((HERE / "manifest.json").read_bytes()), "transfer manifest")
    if mode == "measure":
        output.mkdir(exist_ok=False)
    for name in TIPS:
        repo = objects / name if objects else None
        if repo is not None:
            require(repo.is_dir(), f"missing local repository {repo}")
        saved = output / (name + ".json") if output else None
        print(name, mode, flush=True)
        with TemporaryDirectory() as folder:
            child = stage(folder, name)

            def execute(program, *args):
                subprocess.run([sys.executable, "-E", "-B", "-S", child / program, *args],
                               cwd=child, check=True)

            if mode == "measure":
                execute("trial.py", "--measure", repo, "--out", saved)
            if mode == "replay":
                execute("trial.py", "--replay", repo)
                continue
            execute("trial.py", "--verify", saved)
            if mode in ("rebuild", "measure"):
                copy(saved, child / "results.json")
                execute("rebuild.py", repo)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("measure", "replay", "verify", "rebuild"))
    parser.add_argument("--objects", type=Path, help="parent of three prepared repositories")
    parser.add_argument("--records", type=Path, help="parent of recordings, new for measure")
    args = parser.parse_args()
    if args.action != "verify" and not args.objects:
        parser.error("supply --objects")
    if args.action == "measure" and not args.records:
        parser.error("supply --records with a new directory")
    records = args.records.resolve() if args.records else HERE / "recordings"
    run(args.action, args.objects.resolve() if args.objects else None, records)


if __name__ == "__main__":
    main()
