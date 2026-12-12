# Repeated menus with a late edit

A documentation build turns each tab-separated destination, label and current-page flag into an escaped HTML link. The result must include every link in order. A one-byte edit can mark one link as current even when the rest of the menu repeats.

## Run locally

From this directory in the repository, use CPython 3.10 or later.

```sh
python3 -B check.py
python3 -B bench.py --blocks 3 --seed 173 --raw
```

If these scripts are elsewhere, pass `--repo` with the path to a local speedups checkout. Both commands verify the SHA-256 of `benchmarks/confirmation/K/candidate.py` against the public version at `1feed3b` before loading it. Use `--templates-only` to run without Git history. The standalone `workload.py` also exposes `templates()`, `fresh(records)` and `render(row)` without any runner or Git dependency.

## Inputs

* **Exact** repeats 48 synthetic guide links across 96 pages. Paths share a long prefix.
* **Late edit** changes the last byte of row 4,464 from zero to one, counting from one. The original value returns at the same offset in the next three menus.
* **README** takes the first label for each of 27 local destinations in inline links in the root `README.md` at revision `7dcd5d357cf0e5ba598617a386a899664e44ed0a`. The menu layout is simulated. Each destination gets a page highlighting its own link. The script reads the pinned blob locally as text and never executes it. With a shallow checkout, `--readme FILE` accepts the same bytes. Both paths verify the digest.

## Comparison

Direct mapping calls the renderer for every row. A dictionary renders each distinct row once. The segment method guesses a period from up to three early repeats. It checks aligned blocks against the first template by full string equality, including partial tails. If a block differs, it checks each row and caches repairs. A bad guess can waste work but cannot justify copying a mismatched answer. K gets the same fresh strings and no period hint.

One local smoke run on CPython 3.15.0, macOS arm64, gave these median wall times in microseconds.

| Input | Rows | Distinct | Direct | Dictionary | Segments | K |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact | 4,608 | 48 | 1988.1 | 213.2 | 73.6 | 105.1 |
| Late edit | 4,608 | 49 | 1862.8 | 212.0 | 79.0 | 115.8 |
| README | 729 | 54 | 295.1 | 48.9 | 49.0 | 52.4 |

K beat the dictionary on both regular schedules. The segment check was faster still. On the smaller menu with a moving selection, the dictionary and segment check were close. These figures describe one host and operation.

Each method gets one warmup and 12 timed runs by default. Four-round blocks balance order and predecessors. Timing includes detection, setup and output allocation. Fresh decoding and result checks are separate. The benchmark shows median absolute deviation, each method's reported call counts and its median divided by K's median. Ratios above one favour K. The checker separately observes calls, order, failure cutoffs, HTML, false periods and truncated cycles. K adapts to timing. In a separate four-round run with `--blocks 1`, K made between 49 and 4,608 calls on the same edited batch. Every result still matched.
