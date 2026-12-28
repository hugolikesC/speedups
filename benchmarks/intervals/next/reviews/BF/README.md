# Checking repeated switching plans and interval edits

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with two trusted source files. The script imports both files and checks each engine against the same independent model. It exits unsuccessfully on a mismatch.

A conveyor has three lanes. At each gate, the controller mode selects a lift setting and the next mode. The setting and absolute gate position select an adjacent pair of trays to swap and the work charged to the lifted tray. A plan reports the output tray order, cumulative work in output lane order and which switch fired last. Swapping the first pair and then the second produces a different order from reversing those actions.

The scanner carries tray numbers and loads along each lane. The oracle follows individual trays and bills work to their original numbers, translating to output order only at the end. It never invokes the scanner or join. Both items and reports reject comparison, truth testing and hashing. Checks include exact nested types, the supplied identity on empty operations, mutator returns and every saved answer after later edits and clears.

## Cases

* Ordinary plans use 22 gates, blocks of four and either one or six modes. They mix short and overlapping ranges, duplicate edits, repeated gate visits and clears.
* Adversarial plans use 43 gates and blocks of five, with 256 and 257 modes to exercise dense and sparse storage. Two paths enter the same cycle at different points. Requests end before, at and beyond the cached cycle anchor. Other calls turn over the power, answer and gate caches. Edits change a cycle length, share a gate at different offsets and touch the final clipped block after many incoming modes have filled the range index.

For large repeats up to 2⁶³−1, the fixture has only cycles of length 1, 3 or 5. A controller with S modes must be on a cycle after S visits to one gate. Fifteen more visits restore its mode. Six copies of any permutation of three trays restore their order. The oracle simulates 90 visits, checks that the mode, order and last switch return unchanged, and multiplies the per-tray work increments by the number of full periods. It steps the remainder directly. This argument applies only to these fixtures.

## Scope

Both engines matched the oracle on 1,074 calls each, comprising 410 queries, 610 repeats, 36 replacement batches and 18 clears. All 2,040 saved answers across both engines still matched at the end of their respective cases.

The first 64 adversarial requests increase the repeat count from 1 to 64 along a path with no repeated mode. Inspection predicts 64 one-step scans and 2,016 joins in the candidate. While each edge survives, each distinct count k still folds k − 1 contributions because the path has yet to reach a known route or a cycle. Longer paths permit quadratic total joins over a growing sequence of prefix lengths. These are work counts derived from code. The audit makes no runtime comparison and covers only the scripted valid inputs.
