# Decision record before the new applications

The [earlier plan](PLAN.md) specifies the claim thresholds. This record fixes the mapping, the two passes and the operating conditions. The 24 held-back generators were commissioned separately. Their domains are known. The algorithms were fixed without inspecting their implementations or timing their generated inputs. This is an internal separation of design work. It does not establish statistical independence or representativeness.

## Freeze

* [Program](native/batch.rs) and [selection rule](native/planner.rs). Use Rust 2021, optimization level 3, symbol stripping and overflow checks enabled. The automatic path gets only a file. It looks for entire repeated requests, checks full equality to reuse an answer and samples the first 128 requests only to decide whether to try grouping. It inspects short windows, common keys or repeated endpoints in the relevant operation. Checks for constant data require full equality. It never compares timed candidates on the user input.
* [Six other modes](native/README.md) of the same binary, numbered 0 through 5. These include the direct and grouped controls and the four alternatives. The strongest of these is a more demanding reference than direct evaluation.
* [Python commands](run.py). P is the direct control. F uses the [development choices](README.md) CI, AE, BW and CR for filtered totals, byte searches, paths and range statistics respectively. Use regular CPython 3.13 for pass one and 3.15 for pass two. Reuse the same native builds. Neither the two Python versions nor the two passes are independent computers.
* [Input manifest and schedule](confirm.py). The 24 new applications were sealed before review. The SHA-256 of the sorted list of their file fingerprints is `9db4bdc45dbca18282975e83bba73665e31fa8328e260a2f988fea2595b8737e`. Each line has the hex digest, two spaces, code/name and LF. Order by code, then the names README.md, check.py and workload.py.
* [Process timer](native/clock.rs). Use Rust edition 2021 and optimization level 2. The parent builds the command, then starts the clock immediately before spawning the child. Stop the clock when the process has exited and both output streams have been collected. Check the exit status, empty diagnostic stream and every answer byte before accepting a timing. Writing fixtures, the parent timer's own launch, installing tools and compilation are outside the clock. There are no persisted application indexes. Files and executables may be resident in the OS. The driver differs from the Python development driver and comparisons across these timing runs would confound those changes.

## Sample and decisions

The two groups each contain six applications per operation. Use each at three sizes. A single request gets 96 records, 256 requests get 4,096 records, and 3,072 requests get 32,768 records or 6,144 vertices. Each input has its own seed. Pass two repeats the same files in reverse job order. Every job sees all nine methods in five independently shuffled blocks. Reverse each block in pass two. This gives 144 jobs, 6,480 complete process launches per pass and 12,960 in all. A separate smoke check used only familiar generators, one request and an unrelated seed.

Use every measured repetition, including the first. Divide sums of per-job median times for the same set of jobs. Report A against P, F, 0, the fastest fixed rival for that set, and the sum of each job's best rival median. Contrast familiar and new applications, include every loss and keep ties. Assess the broad target on each operation for all sizes in both passes. Also report the same decision on new applications alone. Use only the per-job best rival when testing the across-the-board target. Label individual 10× wins with the exact comparison.

A nonzero exit or mismatching answer invalidates the job and stops the run for diagnosis. A 300-second limit applies to each group of 45 launches. Keep any failure record. Before rerunning after a code change, disclose the change and which results were already visible. Concurrent heavy local benchmarking is excluded with the project lock. The machine may see normal background and coordination activity.

## Replay on macOS

The new sources are published after the selection commit. From this directory build both commands and use two available Python binaries in place of the versioned names below. Allow several minutes and a quiet machine. Use a fresh output directory.

```sh
out=$(mktemp -d)
rustc --edition=2021 -C opt-level=3 -C strip=symbols -C overflow-checks=yes native/batch.rs -o "$out/batch"
rustc --edition=2021 -C opt-level=2 native/clock.rs -o "$out/clock"
python3.13 -IBS confirm.py 1 "$out/batch" "$out/clock" "$out/one.jsonl"
python3.15 -IBS confirm.py 2 "$out/batch" "$out/clock" "$out/two.jsonl"
```
