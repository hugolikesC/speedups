"""Verify the saved synthetic allocation traces and render the lifecycle checkpoints."""
from hashlib import sha256
import json
from pathlib import Path

import check

HERE = Path(__file__).resolve().parent
FILES = {"direct": "../direct/queries.c", "masked": "../masked/queries.c",
         "python": "../../../../speedups/nested.py", "probe": "probe.py"}


def main():
    print("# Traced memory for checked queries\n")
    print("Separate live allocation traces in bytes for [8,192 possible questions](README.md). "
          "The sparse request reaches 128 questions. The dense one reaches all 8,192. "
          "Borrowed answers point to prebuilt integers. Computed answers create new "
          "integers. Live is measured after dropping the first reply, and Clear after "
          "one edit, a refresh and cache reset. Peak covers construction through "
          "object release. The [speed comparison](../RESULTS.md) uses different inputs. "
          "These are snapshots of tracked allocations, excluding prebuilt inputs, "
          "native library mappings, interpreter startup and process RSS.\n")
    print("The native masked engine allocates storage for the whole question range "
          "on the first nonempty request. This is especially visible on sparse "
          "requests with many inputs. Clearing it frees the table. Native direct "
          "keeps its smaller arrays. The Python engine's retained bytes depend "
          "on the number of questions it used. See the [probe](probe.py) and "
          "[block checks](check.py) for attribution limits.\n")
    sources = {k: sha256((HERE / f).read_bytes()).hexdigest() for k, f in FILES.items()}
    for tag in ("313", "315"):
        filename = f"py{tag}.json"
        record = json.loads((HERE / filename).read_bytes(), object_pairs_hook=check.unique)
        check.verify(record)
        check.require(record["sources"] == sources and record["mode"] == "full"
                      and record["python"].startswith("3." + tag[1:] + "."), "source or version")
        print(f"## CPython [{record['python']}]({filename})\n")
        print("| Inputs | Roots | Payload | Method | Created | Live | Clear | Peak | Released |")
        print("|---:|---:|---|---|---:|---:|---:|---:|---:|")
        names = ("python", "direct", "masked")
        for rows in zip(*(record["methods"][m]["trials"] for m in names), strict=True):
            for name, trial in zip(names, rows):
                b = trial["current_bytes"]
                nums = (b["constructed"], b["first_live"], b["cleared"],
                        trial["peak_through_release_bytes"], b["released"])
                print(f"| {trial['width']} | {trial['roots']} | {trial['payload']} | {name} | "
                      + " | ".join(f"{n:,}" for n in nums) + " |")
        print()


if __name__ == "__main__":
    main()
