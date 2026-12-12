# Can we afford checked, incremental queries?

The [Python comparison](../transfer/RESULTS.md) found that validating every question and read can consume the savings from reuse. Test two separately implemented C11 CPython extensions under the same contract. [Direct](direct/README.md) drops all answers at the first actual change. [Masked](masked/README.md) records the inputs read by each answer, folding them onto at most 1,024 bits. It timestamps changes so it can examine answers last requested many edits ago. Both validate each batch, question, read, child, depth and return value. Callers still supply pure computations. The Python code in each computation remains unchanged.

## Comparisons

Keep the three known groups from [the previous plan](../transfer/PLAN.md) separate. Previous has 24 streams. Project has two reports over one source history with two seeds. New refers to the 22 streams first used in that comparison. All 50 are now known inputs. We use no new selection data here.

Compare both native methods to the packaged Python Checked and Trusted paths, and compare Masked to the better of Simple and Retained per stream. On Previous and New also give that comparison Slots, a direct indexed memo. Keep the original Python F method for Previous. On New use Special, each program's own calculation. For Project include Fresh and Edited and give the specialist comparison the better per stream. These choices fill eight positions in each group. A checked native control better isolates the value of tracking dependencies. A difference in callback implementation or storage can still matter.

## Procedure

Use the same Python calculations, edit dictionaries, orders of requests, scalar type checks, complete answers and input fingerprints as in the previous comparison. Instrumented passes count computation calls separately. Run the independent [strict audit](audit/README.md) and the earlier application checks. Reject incorrect methods and keep a reproducer. Measure on CPython 3.13 and 3.15, one arm64 Mac, PYTHONHASHSEED=280173. Start each pass with fresh engines. Include all checking, edits, answering and releasing the engine. Retain all answers until the clock stops. Compile and load both extensions before any pass. Report that overhead separately. Measure one warmup plus eight position-balanced rounds in each stream. Summarize medians, their sums, wins and losses, including comparisons with custom application code.
