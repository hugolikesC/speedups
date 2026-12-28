# Reusing a result by validating the records a job actually read

A layout engine selects a paragraph, reads its word widths and looks up the available line width. It then considers many possible line breaks to minimize the sum of squared gaps at line ends. Another paragraph may change between jobs. The selected paragraph may even move to a different address. If the engine sees the same inputs, it can return the previous line breaks.

## Checking a dynamic read sequence

Keep one immutable result with the operation version and a log of reads in execution order. Each entry names a logical role and records its revision stamp and payload. On the next job, check the version first. A change requires a fresh computation. Otherwise, resolve each recorded role against the current catalog and compare both fields byte for byte. A recycled identifier or stamp alone cannot establish equality.

Stop at the first difference. Suppose the selector now points to another paragraph. Looking up the previous paragraph could fail because it may no longer exist. Instead, restart the engine and supply the new selector value from the check. More generally, replay all matched values and the first changed value, then resume ordinary lookups. A complete match returns the saved result.

This works because equal inputs up to any read determine the same next request or return. Even on a failed check, the resolver receives exactly the calls a direct run would make, in order. A hit skips the computation and output construction.

## Conditions and costs

Jobs run one at a time. The source must stay fixed during each job. The builder must be a deterministic function of its version and the payloads it reads. It must finish on valid inputs, have no side effects and never retain the reader. Roles, stamps, versions, payloads and results are immutable byte strings. Object identity must be irrelevant. Every relevant option belongs in the version or the recorded inputs. An untracked locale can silently produce stale text.

The first job pays for the full computation and recording. The default limits are four reads and 320 bytes for the version, roles, stamps, payloads and result together. The byte limit excludes object overhead and temporary replay storage. A miss adds comparisons, sizing of the replayed prefix and log maintenance. Building a role index from scratch for each job may consume any savings. Reuse is worthwhile when the skipped computations cover these costs across the entire stream.

## What the demonstration counted

In `experiment.py`, each of three applications processes 48 jobs in six runs of eight. Each job reads three of 8,192 records. Between jobs, four roles move to new addresses and the unused branch changes. Run boundaries change a payload, a stamp, the selector, the version or the last parameter.

For each application, direct execution built 48 answers from scratch. Reuse built six, including the first, and returned all 48 answers in order. Both paths made 144 lookups. Reuse added 322 field comparisons, wrote 18 log slots and replayed eight entries.

* Palette generation computed 12,288 samples directly and 1,536 with reuse.
* Layout tested 14,448 candidate line breaks directly and 1,806 with reuse.
* All-pairs routing performed 82,944 path comparisons directly and 10,368 with reuse.

Reuse depends on the input sequence. Alternating the line width gave no hits in 48 jobs. Both paths tested 14,352 candidate line breaks. After three consecutive builds without a hit or one oversized build, the cache skips recording for five jobs. This can miss reuse when inputs suddenly stabilize.

## Extending the idea to edits

With a complete stream of single-record edits, `trial.py` tracks which views read each slot using a bit mask. An edit flags those views for recomputation. The tests reprice baskets, replay keypad sequences after transition edits and interpolate heights on an edited grid. The adverse case changes a storewide discount used by every basket.
