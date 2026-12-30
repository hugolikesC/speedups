# Order labeled records with Sortfile

Use [Sortfile 1.0.0](https://github.com/hugolikesC/speedups/releases/tag/sortfile-v1.0.0) when a whole file arrives and the result must go to another program or file. The executable opens the file, checks every record and writes the selected original lines. It runs once and exits. It does not start a service or create an index.

## Try the example

The [Unicode 17.0 archive](https://github.com/hugolikesC/speedups/releases/download/sortfile-v1.0.0/sortfile-1.0.0-macos-arm64-unicode-17.0.0.tar.gz) agrees with case folding in the tested CPython 3.15.3 build. Choose the [Unicode 15.1 archive](https://github.com/hugolikesC/speedups/releases/download/sortfile-v1.0.0/sortfile-1.0.0-macos-arm64-unicode-15.1.0.tar.gz) for the tested CPython 3.13.18 behavior. Both executables target Apple Silicon on macOS 13 or newer, with an ad hoc signature. Apple has not notarized them. The [local build](../benchmarks/accelerator/rank-launch/executable/README.md) uses a Rust compiler and your chosen CPython to generate the case-folding table.

Check your download against [the release digests](https://github.com/hugolikesC/speedups/releases/download/sortfile-v1.0.0/SHA256SUMS). Unpack the archive and open its directory. These commands check its contents, compare a short result with the sample output, then print the full result.

```sh
shasum -a 256 -c CHECKSUMS.txt
./sortfile 2 example.tsv | cmp - expected-two.tsv
./sortfile all example.tsv
```

Elm is first because its priority is 1. The other three entries have priority 2. The two fern entries come before Moss after folding. Their labels fold to the same string, so the earlier line stays first.

## Prepare a file

Every line of UTF-8 ends with LF and has three fields separated by literal tabs.

| Field | Requirements |
| --- | --- |
| Priority | Canonical signed decimal integer between −2⁶³ and 2⁶³ − 1. Zero is written `0`. |
| Payload | A compact JSON array of exactly two strings, for example `["fern","green"]`. Spaces between JSON tokens are excluded. Both strings must decode to Unicode scalar values. |
| Identifier | One to 40 printable ASCII bytes, including spaces. |

Use `./sortfile 20 input.tsv > first.tsv` to take the first 20. Always use a separate output path. Shell redirection can empty an input file before the program opens it. Use trusted files that fit in memory.

The first string in the payload is the secondary key. Unicode case folding can expand one character into more than one. It does not normalize combining marks. Neither the second string nor the identifier breaks a tie. The result contains the original bytes, even when the label contains JSON escapes.

## Compare the same workload

The `--eager` option gives an independent algorithm inside the same program. It computes every folded key and orders all positions before selecting a prefix. This is useful when every record shares one priority or the answer includes most of the file.

[First launch and exit](../benchmarks/accelerator/rank-launch/RESULTS.md) and [the second session](../benchmarks/accelerator/rank-launch/REPEAT.md) include complete file handling, using recently written inputs. Eager sorting won some files. For rows already in Python, [ranking by fields or functions](columns.md) avoids serializing them for this command.
