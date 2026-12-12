# Application and export transfer

This optional comparison puts the original C writer and the combined writer through the [same applications and export views](PLAN.md). Both use checked input handling. The driver verifies that the combined source matches the C file included in the package.

## Run from a checkout

Use a trusted checkout and regular GIL-enabled CPython on macOS or Linux. Building the two local extensions requires matching Python headers and a C11 compiler. The script needs no third-party packages, datasets or network. All compiled artifacts go in a temporary directory. Each measurement requires a fresh output file.

```sh
lab=benchmarks/pipeline/accelerated/next/transfer
python3 -I -B -S "$lab/driver.py" --check
PYTHONHASHSEED=280173 python3 -B -S "$lab/driver.py" --measure apps --out apps.json
PYTHONHASHSEED=280173 python3 -B -S "$lab/driver.py" --measure views --out views.json
python3 -I -B -S "$lab/driver.py" --verify apps.json views.json
python3 -I -B -S "$lab/driver.py" --replay apps.json views.json
```

The two measurement commands rely on the environment for the hash seed. Run them in separate quiet processes. Use a different output name for each interpreter. `--check` builds and checks all complete answers without taking measurements. `--verify` checks records offline without compiling or loading native code. It regenerates the input and reference fingerprints from the checkout and checks the source digests, schedule, raw clock fields and medians. `--replay` adds a fresh build and one untimed pass of every method against every reference byte. Neither replay nor verification establishes the accuracy of a historical elapsed time.

## Reading a record

Each `fastrows-transfer-v1` file covers one group. The `labels` list names its eight methods. Per case, `info` describes the frames, reply volume and fingerprints. `rounds[0]` is warmup. Each row contains the order, checked output hash and `ns[method]` pair of first reply and full stream in nanoseconds. Each `medians_ns[method]` pair excludes warmup. The full interval already includes the first reply.

For scripts running from this directory, `driver.verify(driver.t.read(path))` returns a checked record. `driver.costs(record)` returns per-case, per-method medians for complete streams. Pass `column=0` for first replies. The `builds` field records the binary digest and separate build and load costs for Original and Combined. Each process builds Original first. Compiler caches and system libraries can already be warm.

Compare Original with Combined and GraphOriginal with GraphCombined for the effect of changing just the writer. Compare either complete application path with Fast to see the cost of the entire program. These familiar workloads use predeclared calculations or prepared values and retain every output. They do not measure file I/O, Git analysis, an application launch or transport to another process.
