# Change the inputs, keep the programs

## What stays hidden

The [previous comparison](../motifs/PLAN.md) tested twelve new programs on a handful of known inputs. This time keep the twelve N programs unchanged and hold back the generator of eight new types of data. Its SHA-256 is `806e52b8a4b9f2a9c09a27c01b752dff665eb540fedf5fd74017cd0197edb7b2`. The contributor was asked to design four sources with irregularities in recurring records and four that switch between different rhythms. These constructed streams are deliberately challenging inputs for an engine looking for repeated stretches. They are not a sample of arbitrary files.

Publish this plan, the [source](README.md), [checks](check.py), [measurement code](trial.py) and source manifest before opening the generator. Keep all eight types and all functions. Keep every observation. Stop on error and document any repair separately. Count unsupported jobs as losses. This is a transfer test on data and does not test transfer to new functions.

## Workloads

Each new stream is one million bytes. Cross all eight with all twelve programs for a primary set of 96 jobs. Also run the earlier clean repeat, damaged repeat and uniform stream at the same size on all twelve functions. These 36 jobs are development checks. Use the two turns of the generator. Each job uses a scalar seed of 34,155,921 or 60,714,929 plus the zero-based N file index. All versions and references receive the actual expanded bytes without any layout hint.

Run ten methods in three randomized blocks on each job. Seed the schedule with 29557212. Reverse the job and method orders for the second pass. Measure on macOS and Debian ARM64 in a VM on the same physical processor. Report the environments separately. A task wins twice only when the same program on the same class of data passes the stated threshold on both turns.

## Methods and clocks

- Use the [same request program](../request.py) for the two prepared Python solutions and three installed modules. The released engine is [0.2.0](../segments/README.md), the prior candidate handles [one region](../motifs/README.md) and this one can handle multiple regions. Confirm earlier module and command hashes against the previous trial files. Build all executables before timing.
- Each first answer pays for importing a module into a fresh interpreter and executing the first call, including analysis, any proofs or compilation, and production of the result. Source, search path and data are ready. Pure Python functions are already defined. Keep the paired import-plus-call time, and also record import and call separately. Each reported job time is the median of three observations. The better Python baseline uses the lower median per job and clock.
- Record whole-process timings for the same five methods, three corresponding standalone commands and checked and unchecked dedicated C programs. Include launch, file reads, output collection and exit. OS caches can be warm. Require agreement of both trusted Python results, checked C and diagnostics from the new command and module. Compare every timed answer to that reference.

## Decision

Compare sums of per-job medians within a pass. Divide baseline by candidate so above one favors the new engine. Give the 96-job total, individual jobs, each input type, each program and each development stream. Include both C commands and the worst ratio.

1. For a first-answer improvement over the one-region engine require two totals above 1.25, at least 60 of 96 repeated wins, at least six input types with eight repeated wins each, and at least eight programs winning repeatedly on five or more input types. Test separately against 0.2.0.
2. For broad tenfold gains against the better ready Python require both totals above ten and at least 64 individual repeated gains above ten, spanning at least six input types and eight programs. Apply the same rule separately to the first calls after import against the one-region engine as a diagnostic.
3. Require no region skips on the old uniform data. Flag an aggregate cost when either earlier module's total divided by new total falls below 0.95 on either turn for that input. Check damaged and clean data separately without substituting them for the primary panel. Show the observed frequency of more than one successful region.

A single data file is shared across twelve programs within a turn. The 96 tasks are paired comparisons with shared inputs and repeated programs. They are not independent draws from a population.
