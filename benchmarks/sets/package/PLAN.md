# Recheck the installed ranking algorithm on the 34 published streams

## Scope

Compare the checked `speedups.ranking.TopK` API to the fixed [AP
prototype](../AP/engine.py), two standard controls and an application
specialist. This is an engineering follow-up on known inputs. The API
design had access to the original outcomes and controls. The 22 test
streams retain their original label for traceability. They provide
no new holdout evidence.

Keep the [original plan](../PLAN.md), programs, workloads and recordings
unchanged. Freeze the new protocol, measurement and verification code,
package implementation and references to the earlier evidence before
collecting times. Verify the original source manifest and AP selection.
Use the original stream sequence for each panel, regenerating all inputs,
size descriptors and complete reference answers. Check them against the
frozen evidence from both earlier runtimes.

| Panel | Seeds | Streams |
| --- | --- | ---: |
| Development | 346121, 680213 | 12 |
| Test | 796553, 503111 | 22 |

## Fixed methods

| Method | Implementation |
| --- | --- |
| Whole | AV stable full sort |
| Basic | AV heapq.nlargest |
| AP | Earlier fixed choice |
| Control | Specialist for each test application, Whole in development |
| TopK | Checked package API |

Use the historical inputs within the original score bounds of ±10¹².
Each method receives the initial scores and k followed by one batch at
a time. Keep each implementation's own choice of when to rank the
initial values. TopK folds a nonempty first batch into initial selection.
Whole, Basic and AP also compute their initial ranking at construction.

Charge validation to all methods. TopK performs its own checks. For
the other four methods run the identical private constructor check
before creating the engine. Validate every nonempty batch with the
same helper before applying it. The helper checks types, bounds and
uniqueness and saves one old value per ID for possible rollback. The
external check can read from the immutable initial tuple because its
saved values are discarded after the call. No extra score table is
maintained for controls. Empty tuples need no member checks. The
reference validation of the generated sample runs separately outside
the timer.

## Timing

Use ordinary GIL CPython 3.13 and 3.15 with collection enabled and
PYTHONHASHSEED=280173. Process one recording at a time. Each contains
both panels, development first. For each stream perform one excluded
warmup per method followed by ten scored passes. Number the five methods
in table order starting at zero. Take (0, 1, 4, 2, 3), add each offset
modulo five to every entry and include the reversed orders. Order these
ten rows by a digest of the stream key and the row. Each method occupies
each position twice. Each directed adjacent pair occurs twice.

Every pass starts a fresh engine. Use perf_counter_ns to record time
from before construction through receipt of the first answer, and
from before construction through all answers and engine release.
Keep all replies alive at the stop. Exclude module loading, generation,
independent reference checks, explicit pre-call collection and final
reply disposal. Store every raw duration including warmup.

All replies must be exact ordered tuples of plain integer IDs. Compare
every complete answer to the independent full-sort reference after
release. A wrong answer, changed source or input, missing stream or bad
timing invalidates the run. The offline replay executes every method
once per stream without clocks.

## Reporting

Keep development and test, both runtimes, and first and complete costs
separate. The primary outcome is the complete stream median. Represent
twice the median by adding the fifth and sixth sorted nanosecond values.
Divide each control's median by TopK's median on the same stream. Ratios
above one favor TopK. Also compare the faster of Whole and Basic per
stream, using Whole on an exact tie. This comparator has hindsight.

Report sums of medians, geometric means of the ratios, minimum and
maximum, strict wins, ties, losses and the individual streams, including
every faster control. Score ties on unrounded values. There is no
method selection. Shared application code across seeds and repeated
use of known streams limit generalization. The study measures these
inputs and interpreters on one machine.
