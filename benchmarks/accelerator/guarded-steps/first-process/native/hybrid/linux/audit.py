"""Verify both platform records and check identical jobs, results and step counts."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BINDING = ROOT/"binding"
LOOPS = BINDING/"ordinary"


def compare(root, native):
    mac = root/"measurements"
    guest = root/"linux/measurements"
    assert {f.name for f in mac.glob("*.jsonl")} == {f.name for f in guest.glob("*.jsonl")}
    count = 0
    for f in sorted(mac.glob("*.jsonl")):
        a = list(map(json.loads, f.read_bytes().splitlines()))
        b = list(map(json.loads, (guest/f.name).read_bytes().splitlines()))
        head, other = a.pop(0), b.pop(0)
        assert head["system"] == "Darwin" and head["cpu"] == "arm64"
        assert other["system"] == "Linux" and other["cpu"] == "aarch64"
        assert head["sources"] == other["sources"] and head["turn"] == other["turn"]
        assert head.get("group") == other.get("group")
        assert len(a) == len(b)
        for left, right in zip(a, b):
            if native and len(left) == 2:
                assert left == right
                continue
            assert left[:-1] == right[:-1], (f.name, left[0])
            assert len(left[-1]) == len(right[-1])
            count += len(left[-1])
    return count


def materialize(root, mode, tables, pins):
    for k, data in (("TABLES.md", tables), ("measurements.sha256", pins)):
        target = root/"linux"/k
        value = data.encode("utf-8")
        if mode == "write":
            target.write_bytes(value)
        elif target.read_bytes() != value:
            raise ValueError(str(target))


def checked(root, mode, library, engine):
    study = run_path(str(root/"audit.py"))
    replay = mode != "tables"
    guest = root/"linux/measurements"
    if root == ROOT:
        jobs, work, platform, pins = study["checked"](guest, replay, library)
        tables = study["render"](jobs, work, platform).replace("Linux  aarch64", "Linux aarch64")
        for old in ("unseen/", "../applications/", "../../transfer/", "../../../programs/"):
            tables = tables.replace("]("+old, "](../"+old)
        tables = tables.replace("[audit.py](audit.py)", "[the original renderer](../audit.py)")
        tables = tables.replace("](PLAN.md)", "](../PLAN.md)")
    elif root == BINDING:
        jobs, platform, pins = study["rows"](guest, replay)
        tables = study["report"](jobs, platform).replace("](PLAN.md)", "](../PLAN.md)")
    else:
        jobs, work, platform, pins = study["rows"](guest, replay, engine)
        tables = study["report"](jobs, work, platform).replace("](PLAN.md)", "](../PLAN.md)")
        tables = tables.replace("](applications/", "](../applications/")
    tables = tables.replace("# ", "# Debian ARM64 · ", 1)
    materialize(root, mode, tables, pins)
    return compare(root, root == ROOT), platform


def main():
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("write", "verify", "tables"))
    cli.add_argument("--library", type=Path)
    cli.add_argument("--engine", type=Path)
    args = cli.parse_args()
    total = 0
    previous = {}
    for folder in (ROOT, BINDING, LOOPS):
        count, platform = checked(folder, args.mode, args.library, args.engine)
        current = platform["binaries"]
        key = "library" if folder == ROOT else "libstepfast.so"
        assert current[key] == previous.get("library", current[key])
        if folder == LOOPS:
            assert previous["extension"] == current["stepfast_native.abi3.so"]
        previous.update(library=current[key], extension=current.get("stepfast_native.abi3.so"))
        assert platform["python"] == previous.setdefault("python", platform["python"])
        print(folder.name, count, "matching timing positions", flush=True)
        total += count
    assert total == 9216
    print("All 9,216 observation positions correspond across the platforms.")


if __name__ == "__main__":
    main()
