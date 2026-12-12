"""Check the second fixed-row comparison and render its new workloads and allocation probes."""
from statistics import median

import select_rows as study
from select_rows import HERE, t
from sequence_report import ms, table


def aggregate(rows, label, base, method):
    values = [r[base] / r[method] for r in rows.values()]
    a = sum(r[base] for r in rows.values())
    b = sum(r[method] for r in rows.values())
    return [*label, base, ms(a), ms(b), f"{a/b:.3f}×", sum(x > 1 for x in values),
            len(values), f"{min(values):.3f}×", f"{median(values):.3f}×", f"{max(values):.3f}×"]


def memory():
    print("## Traced memory on independent fixtures\n")
    print("The [probe](H/README.md) uses separate processes and generated data. Sizes are "
          "bytes traced by Python, including Python-managed extension scratch. One shot, "
          "sparse and dense are peaks. Stream 1 and last are retained amounts for the "
          "reused writer including generated inputs. Clear drops references and keeps "
          "the layout. These are single observations. No process RSS was measured.\n")
    rows = []
    for version in ("313", "315"):
        catalog = []
        for label in ("Original", "Combined"):
            src = HERE / study.SOURCES[label] / "rows.c"
            path = f"H/{label.lower()}-{version}.json"
            data = t.read(HERE / path)
            t.need(data["extension_source_sha256"] == t.digest(src.read_bytes()) and
                   data["probe_source_sha256"] == t.digest((HERE / "H/memory.py").read_bytes()),
                   "probe source")
            t.need(data["python"].startswith("3." + version[1:] + ".") and data["units"] == "bytes"
                   and [d["width"] for d in data["results"]] == [16, 256, 4096], "probe")
            catalog.append([])
            for item in data["results"]:
                width = item["width"]
                catalog[-1].append([width, item["reply_bytes"], item["expanded_reply_bytes"]])
                measurements = item["methods"]["native"]
                calls, stream = measurements["calls"], measurements["reused_stream"]
                stop = item["checkpoints"][-1]
                ns = [calls[key]["peak"] for key in ("one_shot", "sparse", "dense")]
                ns += [stream[key]["retained"] for key in ("1", str(stop), "clear")]
                t.need(all(type(x) is int and x >= 0 for x in ns), "memory observation")
                rows.append([f'[{label} {data["python"]}]({path})', width, stop, *(f"{x:,}" for x in ns)])
        t.need(catalog[0] == catalog[1], "probe data differs")
    table(["Writer", "Fields", "Last frame", "One shot", "Sparse", "Dense",
           "Stream 1", "Stream last", "Clear"], rows)


def main():
    dev = study.verify(t.read(HERE / "development.json"))
    choice = t.read(HERE / "choice.json")
    t.need(study.choose(dev) == choice and choice["selected"] == "Combined", "choice")
    runs = []
    for tag in ("313", "315"):
        path = f"test-{tag}.json"
        data = study.verify(t.read(HERE / path))
        t.need(data["stage"] == "test" and data["python"].startswith("3." + tag[1:] + ".")
               and data["implementation"] == "CPython", path)
        runs.append((path, data))
    first, second = [data["cases"] for path, data in runs]
    t.need({k: x["info"] for k, x in first.items()} == {k: x["info"] for k, x in second.items()},
           "cross-interpreter data")
    print("# Confirmation on 44 new streams\n")
    print("The [development recording](development.json) [selected](CHOICE.md) "
          "[Combined](combined/README.md) before the new programs were opened. "
          "Original is the [previous checked writer](../native/README.md). Direct takes "
          "the lower median among the specialist, Whole and Unchanged per stream, "
          "separately for the full and first-response clocks. Both native writers "
          "check input types and integer limits. See the [plan](PLAN.md).\n")
    frames = sum(x["info"]["frames"] for x in first.values())
    size = sum(x["info"]["bytes"] for x in first.values())
    print(f"Each pass includes {frames:,} complete replies totalling {size:,} bytes. "
          "Eleven application families each contribute two scenarios and two seeds. "
          "Each row uses the same streams on a single host. Full covers setup, every "
          "reply and releasing the writer. First stops after the initial reply. "
          "Both start with the extension loaded.\n")
    print("## Sums of medians in milliseconds\n")
    print("One warm pass precedes eight balanced rounds. Overall divides the time for "
          "the comparison method by Combined. Wins count strictly lower medians for "
          "Combined. Min, middle and max summarize individual ratios.\n")
    results, setup = [], []
    details = []
    for path, data in runs:
        label = f'[{data["python"]}]({path})'
        for window, column in (("Full", 1), ("First", 0)):
            rows = study.costs(data, column)
            for r in rows.values():
                r["Direct"] = min(r[m] for m in ("Special", "Whole", "Unchanged"))
            for method in ("Original", "Direct"):
                results.append(aggregate(rows, [label, window], method, "Picked"))
            if column == 1:
                details.append((label, data, rows))
        for name, build in data["builds"].items():
            setup.append([label, name, ms(build["build_ns"]), ms(build["load_ns"])])
    table(["CPython", "Clock", "Compared with", "Control", "Combined", "Overall",
           "Wins", "Streams", "Min", "Middle", "Max"], results)
    print("## Build and first load\n")
    print("Single observations in ms from compiling and loading a new binary. "
          "The native paths used separate builds in the same interpreter. "
          "Always include startup when deciding whether to use an optional build.\n")
    table(["CPython", "Writer", "Build", "Load"], setup)
    for label, data, rows in details:
        print(f"## Whole streams in ms on CPython {label}\n")
        values = []
        for key, row in rows.items():
            info = data["cases"][key]["info"]
            values.append([f"[{key}]({key[0]}/README.md)", info["width"], info["frames"],
                           *(ms(row[k]) for k in study.CONFIRM),
                           f'{row["Original"]/row["Picked"]:.3f}×',
                           f'{row["Direct"]/row["Picked"]:.3f}×'])
        table(["Stream", "Fields", "Frames", *study.CONFIRM[:-1], "Combined",
               "Original / Combined", "Direct / Combined"], values)
    memory()
    print("The [driver](select_rows.py) verifies every generated input and reference "
          "output, program hashes, selected method, orders and clocks. Replaying the "
          "native code also needs a working local compiler and matching Python headers.")


if __name__ == "__main__":
    main()
