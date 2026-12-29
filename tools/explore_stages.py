"""Build a local, dependency-free viewer for three registered two-stage experiments."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "benchmarks" / "accelerator"
STUDIES = ("stages", "new-install", "no-install")
FILES = ("py313.json", "py315.json")
METHODS = ("Direct", "Keys", "Author", "Portable", "Bundled")


def verify(folder):
    for args in (("driver.py", "--verify", *FILES), ("tables.py", *FILES, "--check", "RESULTS.md")):
        subprocess.run([sys.executable, "-I", "-B", "-S", *args], cwd=folder, check=True,
                       stdout=subprocess.DEVNULL)


def ns(value):
    if type(value) is not int or not 0 < value < 2**50:
        raise ValueError("invalid elapsed time")
    return value


def calls(lock, record):
    applications = {}
    for key in sorted(lock["entries"], key=lambda s: (len(s), s)):
        entry = lock["entries"][key]
        jobs = []
        for request, reply in zip(entry["jobs"], record["entries"][key]["rows"], strict=True):
            values = dict(zip(reply["order"], reply["ns"], strict=True))
            jobs.append([request["n"], request["k"], *(ns(values[k]) for k in METHODS)])
        if len(jobs) != 30:
            raise ValueError("incomplete application")
        applications[key] = [entry["label"], jobs]
    if len(applications) != 99:
        raise ValueError("incomplete comparison")
    return applications


def launches(lock, record, fresh):
    rows = []
    for job, block in zip(lock["jobs"], record["blocks"], strict=True):
        raw = block["runs"] if fresh else block
        row = {}
        for arm in raw:
            if fresh:
                launch = ns(arm["first"]["launch"])
                install = arm["install"] + launch
                all_in = install + arm["bootstrap"] + arm["venv"]
                values = [ns(install), launch, ns(arm["second"]["launch"]), ns(all_in)]
            else:
                values = [ns(arm["launch"])]
            row[arm["method"]] = values
        if len(row) != 5:
            raise ValueError("incomplete method group")
        rows.append([job["n"], job["k"], row])
    if len(rows) != 20:
        raise ValueError("incomplete catalogue")
    return rows


def render():
    dataset = {}
    builds = set()
    for name in STUDIES:
        folder = ROOT / name
        verify(folder)
        field = "record" if name == "stages" else "data"
        lock = json.loads((folder / "sources.json").read_bytes())[field]
        data = {}
        for filename in FILES:
            record = json.loads((folder / filename).read_bytes())[field]
            if name == "stages":
                data[record["runtime"]["python"]] = calls(lock, record)
            else:
                data[record["python"]] = launches(lock, record, name == "new-install")
        if len(data) != 2 or (builds and set(data) != builds):
            raise ValueError("interpreter mismatch")
        builds = set(data)
        dataset[name] = data
    raw = json.dumps(dataset, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    template = (HERE / "stages.template.html").read_text(encoding="utf8")
    if template.count("@@RECORDS@@") != 1:
        raise ValueError("expected a single measurement block")
    return template.replace("@@RECORDS@@", raw.replace("<", r"\u003c")).encode("utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", type=Path, help="verify exact bytes of a local report")
    group.add_argument("--out", type=Path, help="create a new standalone HTML file")
    args = parser.parse_args()
    data = render()
    if args.check:
        if data != args.check.read_bytes():
            raise SystemExit("viewer differs from regenerated version")
        print("Verified report and all three paired studies.")
    else:
        with args.out.open("xb") as f:
            f.write(data)
        print("Wrote", len(data), "bytes")


if __name__ == "__main__":
    main()
