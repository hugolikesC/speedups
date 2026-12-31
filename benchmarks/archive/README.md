# Replay the package and cache studies

Some recorded Python comparisons verify a digest of every imported file.
Their `speedups/__init__.py` has changed since the experiments ran.
[initializer.py](initializer.py) preserves that file byte for byte from
[the original package revision](https://github.com/hugolikesC/speedups/blob/9472bbc8923e301819a32531b659b27e4c39e20b/speedups/__init__.py).
Its SHA-256 is
`7e8ff3268f0d9787a8b1c712604c601db9bb105d2b06363aac51c3df25bb1bca`.

Run the [full verifier](../../tools/verify.py) as usual. It checks the
current package and then runs the affected historical comparisons in a
temporary copy. Only the initializer is substituted. The original
benchmark scripts verify their own complete input and source manifests.
The measurements, signatures and checks have not been rewritten.

To run one historical command from the repository root, pass the
repository-relative script and its arguments to the [helper](../../tools/historical.py).

~~~sh
python3 -B tools/historical.py benchmarks/batched-cache/cycle/report.py
python3 -B tools/historical.py benchmarks/batched-cache/package/compare.py --check
python3 -B tools/historical.py benchmarks/changes/package/check_package.py
python3 -B tools/historical.py benchmarks/changes/validated/compare.py --check
~~~

The helper copies the relevant directories, checks the archived source
and replaces only the initializer inside the temporary package. Relative
files created there disappear on exit. Capture standard output outside
the helper to keep a report. Use a normal invocation for new measurements
of the installed package.

## Ranking on 0.23.0

The [ranking comparison](../accelerator/rank-route/README.md) recorded all 56 source files in the installed package. The [archived accelerator module](accelerator_023.py) is byte-identical to [the original source](https://github.com/hugolikesC/speedups/blob/3090792dd7fee08d8e7d49c169176ea9785bd187/speedups/accelerator.py). The ranking check builds a temporary copy of that release’s inventory and verifies each file against the original measurement records. From the project root run `python3 -IBS tools/check_accelerator.py --rank-route`.
