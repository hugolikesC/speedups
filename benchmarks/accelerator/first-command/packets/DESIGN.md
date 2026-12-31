# One launch for several different calculations

The [single-request program](../DESIGN.md) combined four exact operations. This experiment asks what happens when a caller already has several independent requests. The new program, [Speedups Packet](../cmd/packet/main.go), accepts a JSON line for each one. A single launch has no earlier run to draw on. The program evaluates requests in order, holds output until all requests pass, writes the answers and exits. There is no persistent cache or worker.

Use [command,expression,data] on each line. The command is sum, ranges, step or walk. The first two use the same expression strings and all four use the same JSON data as in the [individual guide](../RELEASE.md). Use the empty string for the other two expressions. Inputs and outputs are each bounded by 32 MiB. Accept one through 128 requests. There is no assumption that consecutive requests share inputs or even an operation.

## Fixed comparison

The executable has SHA-256 `31a1c90333b28a076082d21d91f3a7b63efc9350f57e32d95b6024fa29fbe8b8` and the individual executable has SHA-256 `c085c12aaeea205e965c26293eff76fe4ca32f535e9d114f644b2ced94d54db5`. Both use Go 1.27.5 on Apple Silicon and the original solvers. The [commitment](RESERVED.txt) covers 24 further applications. Each application gets its own seed from 810641 to 810664 in the established study order. Generate 1, 8 and 32 requests separately with that seed. Keep the input order. Each group of eight contains all four commands.

- B runs the new batch command once.
- S launches [Speedups First 1.0.0](https://github.com/hugolikesC/speedups/releases/tag/first-v1.0.0) separately on each of the same requests, in series. S receives an individual prepared input file and any necessary expression per request. Its time includes launching each process and collecting all answers.
- P uses a single new Python process for the batch and the installed portable [0.27.0 wheel](https://github.com/hugolikesC/speedups/releases/tag/v0.27.0).
- D runs direct application code for the entire batch inside one new Python process.
- X uses one Python process and the application's independently written specialized batch solver. D and X already know the calculation for each job.

All jobs begin with prepared files. Include program startup, reading, parsing, calculation, output capture and exit. Exclude builds, installation, generating inputs, writing those files and parent-side comparison of answers. OS caches may be warm. Every output must match the full sequence of expected results. Single-process Python controls read the same JSON lines as B. Their interpreter and imports are included once per batch.

Use five shuffled blocks per job with every method in each block. Run a second pass with reversed job and method orders and change CPython from 3.13 to 3.15. This gives 3,600 timed batches and 12,720 program launches including S. Calculate ratios of summed medians by batch size. Record wins and losses and the slowest relative result. The main target is a fourfold gain over S at eight requests and a sixteenfold gain at 32, with no loss against S at those sizes. Separately report whether the single-request cost stays within 10% of S in total. Against each Python method check for a twofold gain in total with no job more than 10% slower at that size, on both passes.

The large ratios against S, if achieved, would measure avoiding launches. A caller already grouping requests in a running process has a different baseline.
