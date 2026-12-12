"""Rebuild the complete fresh-process comparison for both interpreter versions."""
import json
from statistics import median

import driver as d


def main():
    print("# A supplier basket in a fresh Python process\n")
    print("Each [trial](PLAN.md) measures process launch, imports, input construction, "
          "the ordered updates, complete output and exit. The native worker receives "
          "a fresh copy of the same prebuilt file on each launch. Staging and compilation "
          "are excluded. Operating system caches can be warm. This experiment does not "
          "time a stable prebuilt path or an engine already open in a long-lived process.\n")
    print("All methods write the same seven answers per frame. Plain recomputes the "
          "basket. Checked and Trusted are the Python package modes. Native loads the "
          "checked C engine using the explicit package helper. Values are medians in ms "
          "over eight balanced rounds after one warmup. Ratios above one favor Native. "
          "Wins compare each matched round, including the worker's entire lifetime.\n")
    print("| CPython | Frames | Bytes | Plain | Checked | Trusted | Native | Checked / Native | "
          "Trusted / Native | Wins vs Checked | Wins vs Plain |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for tag in ("313", "315"):
        path = f"py{tag}.json"
        data = json.loads((d.HERE / path).read_bytes())
        d.verify(data)
        d.require(data["python"].startswith("3." + tag[1:] + ".") and
                  data["files"] == d.hashes(d.source_files(d.HERE.parents[3])), "source or version")
        for case in data["cases"]:
            rounds = [{label: ns for label, ns, _, _ in trial} for trial in case["rounds"]]
            med = {m: median(r[m] for r in rounds) for m in d.METHODS}
            wins = [sum(r["native"] < r[m] for r in rounds) for m in ("checked", "plain")]
            values = [f"[{data['python']}]({path})", f"{case['length']:,}", f"{case['warm'][0][2]:,}",
                      *(f"{med[m]/1e6:.3f}" for m in d.METHODS),
                      *(f"{med[m]/med['native']:.3f}×" for m in ("checked", "trusted")),
                      *(f"{v}/8" for v in wins)]
            print("| " + " | ".join(values) + " |")
    print("\nReproduce with the [driver](README.md). The [in-process comparison](../RESULTS.md) "
          "covers different programs. Treat these as two separate questions.")


if __name__ == "__main__":
    main()
