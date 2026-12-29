# Check designed losses on a heading scanner

The [plan](PLAN.md) compares the original Reference and DL scanners on fifteen designed strings. The separate [optional gate](gate.py) can switch between them. This is a stress test of a particular Markdown subset. The [preceding repository study](../headings/RESULTS.md) used a different workload and selected DL before this follow-up.

The [inputs](cases/) are ordinary JSON data. The field `idea` is an author suggestion and never runs. The driver repeats each UTF-8 cycle enough times to cover at least 65,536 bytes, preserving the prefix, suffix and whole cycles. Each case is checked against the [literal-line oracle](../headings/oracle.py). The exact byte and character lengths can differ.

## Check a published archive

Run from this directory, with `../headings/` from the same source export beside it. Offline verification needs Python 3.10 or newer. No Git checkout, installed package, Markdown collection or network access is needed.

```sh
python3 -IBS driver.py verify
python3 -IBS tables.py --check RESULTS.md
```

The verifier rebuilds every expanded string, route and expected answer and checks source seals, qualification records, order, timing fields, observed import state and failures. It recomputes all paired comparisons for the report. It does not authenticate clock readings. Use `verify --through register` or `verify --through probe` before timings are available.

## Reproduce

Work in a fresh copy with the source files, fifteen `cases/CODE/case.json` files and sibling study, without generated records. Each output is created once. Run only reviewed code. Set `P313` and `P315` to regular GIL CPython 3.13 and 3.15 executables on the same arm64 Mac.

```sh
"$P313" -IBS check.py
"$P315" -IBS check.py
"$P313" -IBS driver.py register
"$P313" -IBS driver.py verify --through register
"$P313" -IBS driver.py probe
"$P315" -IBS driver.py probe
"$P313" -IBS driver.py verify --through probe
```

Freeze the registration, input files, source and probes before timing. A failed qualification blocks timing on both builds. Start the following operations serially.

```sh
"$P313" -IBS driver.py run
"$P315" -IBS driver.py run
"$P313" -IBS driver.py verify
"$P313" -IBS tables.py --out RESULTS.md
"$P313" -IBS tables.py --check RESULTS.md
```

No-clock replay checks every arm once in each condition and checks all synthetic qualification inputs again. The [fixture tests](check.py) cover ties at the exact thresholds, incomplete rows and a panel with no severe losses. On Python 3.11 or newer, `check.py --full` also runs the complete no-clock panel in fresh children without needing generated records.

```sh
"$P313" -IBS driver.py replay
"$P315" -IBS driver.py replay
```

## Interpret the costs

Cold starts with `re` absent. Loaded gives each arm the same preexisting import. Both include compilation from source through the complete answer. Prepared preloads the appropriate scanner or both possibilities for Gate, then returns eight results for the same text. Its per-page durations divide the median batch duration by eight. Its short-batch throughput in MiB/s uses the expanded UTF-8 byte count, even though scanning operates on decoded strings.

[Each child](worker.py) verifies exact answer types and, for repeated scans, equality of all eight answers before returning one to the parent for the full comparison. The records retain whole-interval nanoseconds, the arm, zero-based round, answer digest and whether `re` had loaded by the return. A failed call leaves explicit skipped positions for that arm in the cell. The other comparisons continue.

The primary ratio is Reference time divided by DL time within each round. A severe loss means a median at or below 0.50. The gate's separate rule requires at least a twofold improvement over DL in every severe cell and a median DL/Gate ratio of at least 10/11 in every other cell. A panel without severe losses cannot establish recovery. The gate inspects only a prefix after checking for a hash, so it can spend time on a poor choice. It does not change either original scanner.
