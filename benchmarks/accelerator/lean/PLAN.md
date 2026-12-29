# Lean helpers and time to a first answer

This experiment follows the [no-install comparison](../no-install/PLAN.md). Its two candidates were developed with knowledge of earlier results. All seven methods receive fresh runs. The original twenty input files keep their registered hashes. Two additional seeds provide eight more inputs with the same shapes. These data test a specific deployment and workload family. They do not provide independent evidence about new application families.

## Outcomes fixed before measurement

The primary outcome is elapsed time from process launch to the complete ordered tuple. Compare **Blocks** with Direct, Keys and File, and **LeanNative** with Direct, Keys and Native. Keep each Python build, size and shape separate. The secondary comparisons are LeanNative against Blocks on launch and each candidate against its predecessor on combined setup and cleanup. Always show all seven methods, including Zip, in the component table.

Use all seven paired observations per group. Report the ratio of the reference median to the method median, method wins, exact ties, losses, median paired saving and largest positive paired delay. Use zero for the largest delay when there is no loss. Compute in integer nanoseconds before rounding. Add setup and cleanup inside each observation before comparing. No thresholds, method selection, outlier deletion or extrapolation. A timeout, failed verification or incomplete observation aborts the run. Disclose failures and restart that build in full.

## Inputs and methods

Each UTF-8 line starts with a product label and ends with a tab and a distinct record ID. Prepare extracts the label. Finish applies NFKC normalization, case folding and whitespace collapse. Return a tuple of plain strings in input order. Each seed has 256 and 131072 rows for each of Unique and Shared. Unique retains one label per row. Shared retains 16 or 128 distinct labels respectively.

| Method | Fresh work after preparing the input |
| --- | --- |
| Direct | Apply both functions on every row with nested `map`. |
| Keys | Materialize the labels, build `dict.fromkeys`, finish each distinct label and restore order. |
| File | Import [the original portable file](../../../examples/drop-in/speedups_first.py) and call `map_stages`. |
| Blocks | Import [the experimental file](../../../examples/blocks/speedups_blocks.py) and call `map_stages`. |
| Zip | Import [the portable launcher](../../../examples/first_from_wheel.py), verify the universal wheel and run `map_stages` from the archive. |
| Native | Import [the previous native launcher](../../../examples/native_from_wheel.py). Verify the native wheel, extract three members, call `map_stages_bundled` and clean up. |
| LeanNative | Import [the new native launcher](../../../examples/lean-native/lean_native_from_wheel.py). Verify the same wheel and three decoded payloads, compile Python modules in memory, write the extension, call the same native API and clean up. |

## Pairing and provenance

The original seeds are 16934147, 242908577, 379147891, 659172481 and 926351761. Append 400992997 and 761919990. For indices 0 and 1 these are the leading 32 bits of SHA-256 of canonical JSON `["lean-1","extra",index]` modulo 900000000 plus 100000000. The exact [new-install generator](../new-install/protocol.py) supplies all input bytes and independent answer digests. The twenty original pairs must match [the prior registration](../no-install/sources.json).

Within each seed order cases by the SHA-256 of canonical JSON `["lean-1","job",seed,[size,shape]]`. Sort methods within a case by the digest of `["lean-1","arm",size,shape,method]`. Index this list by offsets 0, 1, 6, 2, 5, 3, 4 plus the zero-based seed index modulo seven. Reverse every order on 3.15. Every method appears once per position per case and build. Each ordered neighboring pair occurs twice per case across the two builds. Run builds separately on the same machine. Pairing cannot remove thermal or scheduling drift.

[The lock](sources.json) records all 28 ordered jobs, five application source hashes, both native wheel hashes, the portable wheel hash and study sources. The [controller](driver.py) loads a private instance of the pinned [earlier controller](../no-install/driver.py) and sets its protocol to [this study](study.py). Process creation, input staging, marker handling, preflight and postflight checks stay the same. [The checker](check.py) also compares the worker’s two callbacks, Keys and native callback wrapper against the earlier syntax trees. No earlier timing record is used.

## Clock and assumptions

Each build uses 196 independent regular arm64 macOS CPython 3.13 or 3.15 processes with `-I -B -S -X utf8`, hash randomization enabled, fresh working directory, HOME and TMPDIR, and one application batch. Use trusted local source and wheels with no concurrent modifications. The controller prepares inputs and copies the verified application and worker source bytes to a new directory without precompiled application bytecode. This simulates files already available to the caller. Controller checks and input generation are outside launch. No installation, network access, training, application probe or warmup is required. Operating-system caches may be warm.

Use `perf_counter_ns` from immediately before `Popen` through parent receipt of the ready byte. The complete tuple must already be resident, and required launcher cleanup must have finished. Include process creation, interpreter startup, worker parsing, dispatch, loading source and wheels, every launcher checksum, reading the input, computing the complete reply and signaling. Direct, Keys, File and Blocks use trusted local code with no per-launch integrity wrapper.

- Startup ends when the parent receives an early worker signal and may overlap later child work.
- Read includes the common Unicode import, file read, decoding and line splitting.
- Setup covers dispatch and method-specific loading through map entry. Direct and Keys have zero separate setup.
- Compute includes the full call with any lazy imports. Native cleanup includes an origin snapshot, callback return and file and module cleanup.
- Inner spans setup through cleanup. Each column of component medians stands alone.

After acknowledgment verify interpreter flags, source and module origins, removal of the native temporary directory, exact result types and length, input digest and ordered answer digest. Validation, tuple serialization and process shutdown are outside launch. This measures first availability inside the application.
