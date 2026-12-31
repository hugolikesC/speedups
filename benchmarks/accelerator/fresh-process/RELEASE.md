# Speedups Batch 1.0.0

Answer a whole list of questions in one invocation. The executable accepts four operations. It counts records and sums weights inside key bands and position windows, counts overlapping byte strings in windows, checks directed graph reachability, and returns the minimum, maximum and sum for a range. It needs no database, prior index, network, service or training run.

## Run an example

The macOS build is for Apple Silicon and targets macOS 11 or later. Its ad hoc linker signature is not an Apple notarization. Verify the release checksum before use. If you prefer building from source, the archive includes the Rust code. The Python example is optional.

From the extracted directory run these commands.

```sh
shasum -a 256 -c CHECKSUMS.txt
./speedups-batch examples/text.sb > result.bin
cmp result.bin examples/text.expected
od -An -tx1 result.bin
```

Expect `02 00 00 00 01 00 00 00`. In the word banana the pattern ana occurs twice, once starting at position 1 and once at 3. The two matches share the middle a. The second request counts na inside the three bytes at positions 1 through 3.

With Python 3.10 or newer, run `python3 -IBS examples.py` to check all four operations and all seven modes. Use the helper from this directory to try a new request.

```python
from speedups_batch import solve

readings = ((8, 11), (3, -2), (6, 14))
print(solve("rect", readings, ((0, 3, 3, 8),)))
print(solve("text", b"aaaa", ((0, 4, b"aa"),)))
print(solve("reach", ((1,), (2,), ()), ((0, 2), (2, 0))))
print(solve("span", (8, -3, 5, 2), ((0, 4), (3, 3))))
```

The results are `((2, 12),)`, `(3,)`, `(True, False)` and `((-3, 8, 12), (None, None, 0))`. Intervals include their lower limit and exclude their upper limit. All data and requests for an operation belong in one call.

The helper creates a temporary input file for each call and starts the executable. Its Python startup, conversion, temporary-file handling and answer unpacking add costs outside the published command measurements. For an existing SB01 input file use the command directly. `FORMAT.md` defines the binary format and limits. Use trusted local files and programs only. This is a batch tool with integer and byte operations.

## Build from source

Use a recent stable Rust compiler with edition 2021 support from the project directory. The test build used rustc 1.100.1. There are no third-party crates.

```sh
rustc --edition=2021 -C opt-level=3 -C strip=symbols -C overflow-checks=yes native/batch.rs -o speedups-batch
rustc --edition=2021 --test -C overflow-checks=yes native/batch.rs -o tests
./tests --test-threads=1
```

## What was measured

In two passes on one Mac, the automatic command beat the stronger of the two Python designs in aggregate by 5.52× and 4.99×. A fixed compiled alternative beat the automatic command in total in both passes. For example, try `./speedups-batch 5 examples/span.sb` with output redirected to a file. All modes have the same answer contract. Real savings depend on the calculation, inputs, alternative and cost of conversion.

[All timings and losses](https://github.com/hugolikesC/speedups/blob/2f6fe9e862fee5945f66ceeec032656b5bcf7466/benchmarks/accelerator/fresh-process/RESULTS.md) · [Original decision record](https://github.com/hugolikesC/speedups/blob/20fad94a91421657b8eddb94b0d89c175a25bc92/benchmarks/accelerator/fresh-process/DECISION.md)
