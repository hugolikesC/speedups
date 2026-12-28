# First result from a new interpreter

**Primary comparison**. From immediately before launching Python to the first complete in-memory reply, does `map_once` beat `tuple(map(fn, items))` on the same valid input? Compare the medians in every source-only cell, separately by interpreter. Keep all results, including ties and regressions. Report the same comparison with installed package bytecode and the first call after imports as secondary outcomes. Never choose a test case, treatment order, tuning setting or control based on timings.

## Work

Every input is one nonempty tuple. The required answer is an equally long plain tuple in the same order. The two tasks are Unicode product label cleanup (NFKC normalization, case folding, splitting on whitespace and rejoining with single spaces) and adding one to a plain integer. The second task tests whether skipping cheap operations is worth the overhead. No files contain personal data.

Test both tasks at 16, 1,024 and 16,384 positions with repeated values and with all values unique. The repeated cases use a vocabulary of `max(2, min(128, n//16))` values. Add a 65,536-position repeated label case to give import costs a chance to be recovered. This extra case has no matching large unique control. Make each input file a sequence of UTF-8 lines. Decode the entire tuple separately in each process. Neither equal object identity nor previously computed Python string hashes are prerequisites. Do not compare a shared sequence of pre-hashed identifiers with freshly decoded data.

Use held seeds 139 and 307. Training seeds 401 and 617 give different values at the same size and repetition rate. No application example or calibration is shared across processes. Keep training files prepared outside both clocks to represent existing data. Reading and decoding them is charged to the method that requires them.

## Four fresh processes per block

| Arm | Implementation |
| --- | --- |
| D | The direct call `tuple(map(fn, items))` |
| C | The identical direct call in another fresh process, a noise control |
| M | `from speedups.first import map_once` followed by `map_once(fn, items)` |
| T | Speedups 0.19.0 creates `Accelerator().map(fn).streams(baseline=hand)`, tunes and runs one one-frame report |

D and C use the same code without importing the package. Do not substitute C for D or pick the faster of them. The baseline in T uses the same direct loop on the one frame and wraps its answer as required by the stream API. T tunes from scratch on two independent one-frame examples. It uses no grouping and the original default guards. Four measured rounds per method per sample follow the tuner's own warm calls. The configured method must save at least 10% of total sample time with no sample more than 20% slower. Count binding, reading both samples, all checks and calibration, dispatch and taking the complete reply. No native builds, retained tables, saved decisions, application warm-up calls or trials on the held batch are allowed before the measurement.

A job runs once per process. For each seed and each of the 13 cases, run all four rows of a four-treatment Williams square. Each method appears once at each position. Every directed pair of distinct methods occurs once as successive calls within rows. Use deterministic SHA-256 ordering of the treatment labels, rows and cases as specified in [protocol.py](protocol.py). Interleave cases across rows. There are eight paired blocks per cell, four per held input, and 832 child processes per Python version. Start with CPython 3.13 then repeat with CPython 3.15 on the same host. Do not run concurrent measurements. Do not trim outliers. A failed child, changed result, unexpected route or invalid record aborts that recording.

## Clock boundaries

Run regular GIL CPython on macOS or Linux. Spawn a new interpreter with the same flags and hash seed 719803 for each observation. Disable site imports, bytecode writes and inherited Python environment settings. Give both package versions separate clean directories with the same layout, containing only the registered Python sources and the common worker. For the primary run there are no package bytecode files. For the secondary run precompile both packages with normal timestamp invalidation outside the measurements. The worker script is always executed from source. Standard library bytecode and the operating system file cache can be warm in both sections. No claim about first boot, installation or disk cache eviction follows from this design.

1. **Process to reply.** In the parent use `perf_counter_ns` immediately before `Popen` and stop upon reading a single ready byte. This includes interpreter launch, application and package imports, common input reading, the first call and signaling. The child retains the result. It waits for an acknowledgment before verification and logging. Exit, serialization, transfers of the result for verification and disposal are excluded.
2. **Call after import.** In that same child start just before executing D, C or M. For T start before creating the accelerator. Stop with the complete answer in memory before signaling. This represents an imported application with available inputs. Any remaining lazy imports, planning, cache construction and callbacks count. No application job has run yet. This nested observation shares the process measurement.
3. **Breakdown.** Preserve the input read, explicit package import, setup through the end of tuning for T, and final execution intervals. D, C and M have no separate offline fitting step. Any work inside M is charged in full. The remaining process time also includes interpreter startup, application imports, scheduling and interprocess communication. Do not report that remainder as a package import time.

## Validation and reporting

Register the protocol, scripts, pinned package sources, scheduler, jobs and expected results before timing. Check the exact outer tuple and element types, lengths, input and answer identities and all output positions after the ready signal. Preserve raw integer nanoseconds and the training log of each T process. Recompute the tuning decision and validate all schedules, clocks and fingerprints offline. Replaying choices checks outputs without remeasuring elapsed time or silently replacing a recorded decision.

For each arm use the median of eight observations per cell. Divide D and T by M using unrounded medians. A ratio above one favors M. Count strict paired M wins over D and report the median absolute D–C gap as an indication of run-to-run variation. A small difference compared with this gap warrants caution. The paired observations share hardware, file cache and synthetic jobs. The second direct run does not yield a confidence interval. Report both interpreters, both clock boundaries and both bytecode conditions separately. Do not extrapolate to arbitrary callbacks or production traffic.
