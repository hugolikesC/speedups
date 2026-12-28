# Can an engine reuse work when it receives only full snapshots?

A caller hands the engine one complete byte string at a time and needs the whole answer immediately. It supplies an application-specific scan and an associative, order-preserving merge. For all byte strings, merging their scan results must equal scanning their concatenation. The empty scan is the identity. The engine gets no offsets, differences, future snapshots or hints about content. Finding opportunities to reuse prior work is part of its cost.

## Register before collecting

The general candidates are T, U, V, W and X. Whole scans the entire byte string. Positional is the second general baseline. Control on development is another independent run of Whole to fill the same eight positions. On test it is the application author's specialist, which can use a different algorithm. Only the five candidates are eligible for selection.

Freeze the candidates, both baselines, validation, development streams, audit, analysis, protocol and this plan in `sources.json`. Use only development for the decision. Run on one machine with regular GIL-enabled CPython 3.13 and 3.15 and `PYTHONHASHSEED=280173`. Use development seeds **6547231** and **2871069**. Six profiles give twelve streams, in profile order within each seed.

| Profile | Snapshot changes | Summary |
| --- | --- | --- |
| typing-burst | Local insertions, removals and occasional pastes | Line lengths and widest line |
| rolling-log | Append packets and drop a moving prefix | LF and CRLF counts |
| sensor-patches | Scattered readings and replacement spans | Count, sum and range |
| tile-reorder | Move groups of repeated tiles and add or remove tiles | Consecutive byte runs |
| draft-undo | Edit, undo, redo and save equal content | Whitespace-delimited words |
| fresh-buffers | Mostly unrelated buffers with occasional local edits | Three byte counts |

Each development stream has 52 snapshots. The byte distributions model access patterns in software. They are synthetic. An application design matters as much as an individual seed.

## Fix one method

For every stream, run one unscored warm pass followed by eight scored rounds. Each method appears once at every position. Every ordered pair of different methods occurs once as consecutive neighbors within the scored rounds. The schedule comes from the shared [edit protocol](../edit_trials.py) and [sequence scheduler](../sequence_trials.py), keyed by the stream name.

Record two elapsed durations in nanoseconds per scored method and stream round. Full starts immediately before constructing the engine and ends after all calls and release. First uses the same start and stops after receiving the initial reply. All answers stay live until the full clock stops. Exclude module imports, input generation, validation, work analysis, explicit garbage collection before a run and post-run comparisons. Each engine starts fresh. No state carries from the warm pass.

Use only full CPython 3.13 development durations to select. Take the arithmetic mean of positions four and five in the sorted eight readings per method and stream. Maximize the geometric mean of the twelve paired Whole-to-method ratios. The Whole product is common to every candidate, so minimize the exact product of the twelve sums of the two middle durations. The common power of two cancels. Resolve exact ties alphabetically. Select even if all candidates trail Whole. A correctness or audit failure stops the study for investigation.

## Transfer after publishing the choice

Publish the development evidence and `choice.json` before opening the new applications. Use folders AC through AM in order, with test seeds **9136407** and **3782451** within each folder. Eleven applications give 22 streams. Freeze the workload source identities in each test record. Both runtimes keep the original selection. Show all methods and preserve any losses.

For each group and runtime report sums of stream medians, paired geometric means, strict wins, ties, losses and ratio ranges. Report construction through first reply separately. Use unrounded values for decisions and comparisons. The additional seeds repeat a design. The results describe these workloads and this machine.

Check every reply against the independent oracle with strict nested scalar types after timing. Instrument separately. Record scan calls, bytes passed to scan and merge calls for every method, including the specialist. Repeat these counts independently during collection and replay. An engine can examine bytes outside scan, and a specialist can bypass both callbacks. Counts alone cannot establish latency, total memory traffic or memory use.
