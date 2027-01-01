# First-use byte scans

The previous [loop reader](../first-process/native/hybrid/binding/ordinary/command/RESULTS.md) was limited to integer ranges. ByteStep receives a separate file. It reads every input byte. The setup includes parsing and validating the supplied function, choosing an execution route and constructing any tables or native code. No saved compilations or work from a previous request.

## Before seeing the new set

Use the twelve [I files](examples) for development. The separate J panel contains twelve files by another AI contributor under the same scalar Python contract. The SHA-256 of its sorted checksum list, committed [before development finished](https://github.com/hugolikesC/speedups/commit/411332e6), is `efc8c4562464948acc53d2f1bfb77c27c291e2587be11fd6e34578b9b81dfa20`. Freeze the code, adapters, input definitions, harness and decision rule before opening J. Keep all files. Report any refusal, stop on an incorrect answer and keep the original attempt distinct from any repairs. A problem rejected by the candidate counts as a loss.

## Data and timing

- **Source.** The first 1,000,000 bytes of the concatenation in lexical path order of Python files under `benchmarks/accelerator/ordinary-loops` at [56c27d16](https://github.com/hugolikesC/speedups/commit/56c27d16). Both passes use the same file with different function seeds. This represents structured input, even for operations where it has no domain interpretation.
- **Uniform.** A separate 1,000,000-byte pseudorandom buffer on each pass. Use [the exact generator](inputs.py) and [file checksums](data.sha256). Treat the data as synthetic bytes.
- **Tiny.** 64 pseudorandom bytes per pass. Keep this comparison separate from both large inputs.

Use two passes. For each program, set the seed to 1,345,593 or 86,711,799 plus its zero-based index in numeric I then J order. Shuffle jobs and three blocks of six methods using a fixed seed. Reverse job and within-job method order for the second pass. Every observation executes a fresh command including file reads, answer collection and exit. Time all of the following on equal input.

| Method | Prior preparation |
| --- | --- |
| Original and alternative Python | Installed CPython. Read the same source and input file in both. Builtin and standard library functions allowed. |
| ByteStep automatic and forced native | The same installed generic binary. In automatic mode, use direct interpretation on small files, try an exact finite transition table on eligible large files (including omitting byte values proved neutral in every reachable control state), and use checked native compilation for the remainder. Forced native skips both shortcuts. |
| Checked and unchecked C | Separate executable per file, compiled with `cc -std=c11 -O3` from an independent syntax tree translation. Validate the checked program against both Python results before using unchecked C on that input. |

Also measure the first calculation with bytes in memory. Charge ByteStep for parsing and compilation. Python starts with the chosen function ready. Both format the answer on this clock. Dedicated C is compared on whole commands only. The engine records its chosen method as part of the same call. Tool installation and input generation are excluded. Do not flush filesystem or OS caches.

## Decisions

Use the median of three observations per method on each job. Compare sums of medians, one vote for each input and file in a group. Select the lower Python median per job and clock. Report individual wins, losses and repeated tenfold wins.

The primary test on J uses **whole commands, the source corpus and the better Python control**. Require a ratio above 2 on each pass and at least nine of twelve files faster twice. Separately require an aggregate above 10 on both passes and eight of twelve individual gains over 10 on both for a broad tenfold result. Report the same tests separately on uniform inputs. Compare the automatic and native calculations on all J files and on the subset using tables. Include the aggregate cost of failed table searches on native jobs. Show both C controls and retain the short cases. No pooling across systems, panels or sizes to decide a pass.
