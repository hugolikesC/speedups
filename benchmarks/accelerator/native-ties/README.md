# Compiled two-key ranking with no saved answers

[Plan](PLAN.md) · [Findings](SUMMARY.md) · [All medians and losses](RESULTS.md) · [Installed API](../../../docs/order.md)

The two C implementations handle the same stable ordering problem as the [portable methods](../ties/README.md). [Chains](buckets/README.md) uses groups of linked positions. [Radix](runs/README.md) skips constant bytes of signed 64-bit integers and can use stable merges for other keys. Each supplies a callable `rank(rows, primary, secondary, limit=None)`. When ties cross the cutoff, all members of the boundary group participate. Plain tuples and pure total key functions are required. Use a single exact built-in type per key function from `int`, `str` or `bytes`. No callback may depend on how often it runs.

## Verify the evidence

All three commands work on a complete checkout without loading a native module. The third reads both studies, reconstructs the shuffled schedules, checks the input and output references against both manifests, checks all four receipt chains and deliberately alters 12 records in memory to test rejection.

```sh
python3 -IBS experiment.py verify
python3 -IBS tables.py --check RESULTS.md
python3 -IBS ../ties/audit.py .. --self-test
```

The [3.13 receipt](modules313.json) and [3.15 receipt](modules315.json) contain binary identities, source hashes and the results of stricter checks. The [development](development.json) and [confirmation](confirmation.json) schedules refer to the exact earlier job descriptions. The `data` arrays in the per-build recordings follow that order. Each row of times corresponds positionally to one shuffled list of methods, in nanoseconds. The runner requested lower scheduling priority. The three stages of qualification, checking every required callback and clocking fresh calls ran in separate processes. All observations were kept.

## Rebuild and check the kernels

Use a trusted source copy with matching headers, SDK, compiler and Apple Silicon CPython. Set `P13` and `P15` to the actual executable paths, and `WORK` to a scratch location. Both extension images must reproduce the recorded fingerprints before a live job check. Independent build scripts beside each kernel use the host defaults for local testing. The recorded study used [these release flags](compile_rank.py) on macOS and required byte-identical rebuilds. Compiler or header changes can alter a binary.

```sh
"$P13" -IBS compile_rank.py "$WORK/313"
"$P15" -IBS compile_rank.py "$WORK/315"
for stage in development confirmation
do
    "$P13" -IBS -bb experiment.py check "$stage" --modules "$WORK/313"
    "$P15" -IBS -bb experiment.py check "$stage" --modules "$WORK/315"
done
```

To record new timings use a second scratch copy of this study, retaining the adjacent archived portable study with DC as the selected control. Move the two `modules*.json` files, six development and confirmation JSON files and `choice.json` aside there. For each interpreter run `experiment.py register --modules DIR` with the corresponding directory. Run `experiment.py freeze development` once. Use the commands above replacing `check` with `trial` for development. Then run `experiment.py choose` and `experiment.py freeze confirmation` once. Run the confirmation trial on 3.15 followed by 3.13. Finish with `experiment.py verify` and `tables.py`. Fresh timings can produce a different winner. The independent verifier checks the archived record only.

## Limits

The compiled study clock excludes importing Python, building or installing modules, input creation and output disposal. Dictionary grouping and native ordering have different costs, even when they call the same callbacks. A single large tie can erase every saving in callback count. A method that wins on total time can still lose most head-to-head comparisons. The [release guide](../../../docs/first-install.md) explains which optional wheels include Chains.
