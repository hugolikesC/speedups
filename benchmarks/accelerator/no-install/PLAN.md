# Local files to a first answer

The question is whether an application starting from local files can produce its first complete tuple sooner by using Speedups 0.21.0. The primary outcome is launch time for each of File, Zip and Native against **both** Direct and Keys, separately for each input shape, size and Python build. No application training, package installation or preparatory child launch is part of a trial.

## Work and allocation

Use the exact 20 UTF-8 catalogue files and independent answer digests from [new-install](../new-install/PLAN.md). Only its registered inputs, wheel identities, codec and generator carry over. Collect fresh timings for all five methods. The seeds are 16934147, 242908577, 379147891, 659172481 and 926351761. Each seed has 256 and 131072 rows with Unique or Shared labels. Rows differ by record ID. Splitting at the tab gives either entirely unique labels or 16 and 128 distinct labels for the two shared sizes. Normalize each label with NFKC, case folding and whitespace collapse. Return a tuple of plain strings in input order.

| Method | Work within one fresh interpreter |
| --- | --- |
| Direct | Apply the two functions using nested `map` and materialize one tuple. |
| Keys | Materialize labels, use `dict.fromkeys`, normalize once per label and expand in order. |
| File | Import the trusted local `speedups_first.py` source and call `map_stages`. |
| Zip | Import `first_from_wheel.py` and use its default `load_stages` path. Verify the entire portable wheel, import the Python source from it and call `map_stages`. |
| Native | Import `native_from_wheel.py` and use `run_with_wheel`. Verify the matching wheel, extract and import three members, call `map_stages_bundled` and complete launcher cleanup. |

Per build, run each method once for every input, in blocks of five independent processes. `sources.json` fixes all orders. Within each seed sort cases by SHA-256 of the canonical JSON array `["no-install-1","job",seed,[n,shape]]`. For each case sort methods using `["no-install-1","arm",n,shape,method]`. Index that list by offsets 0, 1, 4, 2, 3 plus the zero-based seed index modulo five. Reverse each order on 3.15. Every method occupies every position once per case per build. Each directed neighboring pair occurs twice per case across the two builds. The builds run separately. This design cannot remove machine drift.

## Clock boundary

The controller stages identical source bytes and input files locally. It checks script and wheel pins before and after the experiment. These controls assume all files are trusted and unchanged. As in ordinary source imports, File and the two controls pay no extra per-launch integrity wrapper. Both wheel launchers perform their own full archive checks inside every measured launch. Keep the registered files local and the machine otherwise quiet. Interpreter, file, binary and operating-system caches may be warm.

Use a fresh isolated regular arm64 macOS CPython 3.13 or 3.15 process per arm with `-I -B -S -X utf8`. Give it a new working directory, HOME and TMPDIR. Use fresh source copies without precompiled application bytecode. Isolation leaves ordinary hash randomization enabled. Each child has exactly one application batch. Start the parent nanosecond clock immediately before `Popen`. Stop when the parent receives the ready byte with the full tuple resident, **after** method return and any required launcher cleanup. Include process creation, interpreter startup, worker parsing, dispatch, all imports, checksum work, extraction, file reading, UTF-8 decoding, computation and signaling. The caller consumes a tuple in process. Serialization, transmission and interpreter shutdown fall outside the measurement.

- Startup ends when the parent receives the first worker byte. It may overlap subsequent child work.
- Read includes the Unicode import, reading, decoding and splitting lines.
- Setup begins after input preparation. It covers launcher import, verification, archive and module loading up to the map call. Direct and Keys have zero separate setup.
- Compute includes the full public call and any lazy imports it performs. Native cleanup includes a small origin snapshot, callback return, module removal and temporary directory cleanup.
- Inner is setup plus compute plus cleanup. All these intervals are nested in launch. Timings use `perf_counter_ns` without overhead subtraction.

After acknowledgment, check worker flags, active modules, script and archive origins, native extraction and cleanup, exact tuple and element types, input and ordered answer digests. A failed observation, timeout or mismatch aborts the run. Do not replace individual outliers. Rerun a failed build in full and disclose the failure.

## Analysis and limits

For each group report the five-seed median launch time, each control median divided by the candidate median, paired wins, ties and losses, and the largest positive candidate delay against each control. Compare raw integer nanoseconds before rounding. Show component medians separately. Keep all controls and losses. Five trials in one environment are descriptive. The design gives no universal crossover point, cold-disk estimate, first-ever binary execution guarantee or causal comparison with runs from other studies.
