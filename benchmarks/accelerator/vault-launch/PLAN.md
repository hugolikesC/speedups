# A complete index, starting before the process

How much time does a heading scanner save when a caller starts Python to read an entire collection and waits for the last output byte? Use the frozen [Speedups Galaxy distribution](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.0.0). No personal vault or running editor enters this task.

## Fixed work and controls

Use the original ZIP with SHA-256 `4c6caaada2c266668017b288f118842322d5224615440f1b6594671f13fe736c`. Check the archive before registration. Extract it once to an empty temporary location for two of the tasks. Reject path aliases and nonregular members. The 500 UTF-8 Markdown files total 1,926,153 bytes. They include the reports from which some earlier experimental pages were drawn. They form a new packaging and input task with overlapping subject matter. No claim of independent generalization to other projects follows.

- **Folder** is primary. Recursively discover all Markdown files in the pristine extracted vault. Read, decode and index each file once in canonical relative path order.
- **Zip** operates on the downloaded ZIP itself. Enumerate all members and decompress just the Markdown members through the standard ZIP reader, including its normal checks.
- **Home** reads only `Start Here.md` in the extracted folder. This 1,720-byte note is a control for launch overhead.

Use the three installed modules from the [native scanner study](../native-headings/PLAN.md) with matching binary and Python cache checks. Reference and DL call `tuple(map(headings, pages))`. Native uses `batch(pages)`. All arms use a common script that imports JSON support before the chosen scanner. On both builds JSON brings in the regular expression library, so Reference shares an import with the output path. Each method must write exactly one UTF-8 JSON array and one LF to stdout. Each entry contains the normalized relative filename and all heading pairs in page order. The complete result has 1,906 headings and 103,220 bytes. Home has two headings and 78 bytes. An [independent line parser](../headings/oracle.py) supplies the answers. Check every byte before accepting each result.

## What the caller pays

Each observation starts a fresh regular CPython 3.13.18 or 3.15.3 process on an arm64 Mac. The parent prepares arguments, starts a monotonic nanosecond clock immediately before launching the interpreter, drains stdout and stderr and stops the clock after exit. Include loading the script, bytecode or extension imports, input discovery as specified, file I/O, ZIP handling when requested, parsing, complete JSON serialization, transport and process shutdown. Give each launch 15 seconds. Do not subtract an empty launcher. Exclude download, extraction for Folder and Home, building or installing modules, checking inputs in the parent, comparing answers and writing the archive of timings. Installed files and OS caches can be warm.

## Order and decision

There are 12 rounds per task and build. Rotate Folder, Zip, Home one step to the left each round. Use the six lexicographic permutations of the tuple Reference, DL, Native in its given order for rounds zero through five. Repeat them in reverse sequence for rounds six through eleven. Reverse every triple on 3.15. This schedules 108 fresh processes on each build and balances each arm by position and pair order. Run without other project timings active. Verify each of the nine combinations on each build without reading a clock before starting.

In each round divide the control duration by Native duration. Report the exact median of the twelve ratios before rounding, both central ratios averaged, plus range, wins, ties and losses. Show absolute median waits. The **primary decision** requires a median ratio strictly above 1 for each control on each build in Folder. Zip and Home are separate secondary results. Report wins and losses as observed on this host. A small numerical win alone cannot establish a reliable gain.

On a timeout, nonzero exit, unexpected stderr or incorrect output, keep the failure and mark subsequent launches for that arm and task as skipped. Keep other observations. Any missing primary pair makes the decision inconclusive. Never discard or replace an outlier. Recheck all inputs, code, modules, schedules, raw records and generated tables. Offline verification can reconstruct calculations and check registration. Only a live execution can exercise the commands, and neither operation authenticates a past clock.
