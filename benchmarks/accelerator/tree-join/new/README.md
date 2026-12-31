# Reserved workloads

The [selection and evaluation rules](../PLAN.md) were published at [ec82ae5d](https://github.com/hugolikesC/speedups/commit/ec82ae5d58f1cf42f19f64d87aa9ffff21d56647) before examining these files for integration. Each folder contains a synthetic workload, a local check and a short description. All 72 files match the reserved manifest. The generators were asked to model ordinary activities with 3 to 7 tables, bounded integer weights and sufficiently limited numbers of complete matches that the direct controls could run. This sampling restriction matters. Extreme fanout is tested separately.

To check the manifest and all implementations, start in the parent directory. Use the build in the [main guide](../README.md).

```sh
python3 -IBS -c 'import sys; sys.path.insert(0,"."); import confirm; assert confirm.seal(confirm.HERE/"new")==confirm.MANIFEST'
python3 -IBS -bb fixtures.py "$out/join" --folder new
```

To collect fresh whole-command timings, keep all paths in a private temporary directory and use the same compiled program on each pass. The runner creates the output file and refuses to overwrite it. It executes all five commands even for the controlled examples with millions of matches. SQLite may use temporary disk space.

```sh
rustc --edition=2021 -C opt-level=2 native/clock.rs -o "$out/clock"
python3.13 -IBS -bb confirm.py 1 "$out/join" "$out/clock" "$out/join-1.jsonl"
python3.15 -IBS -bb confirm.py 2 "$out/join" "$out/clock" "$out/join-2.jsonl"
```
