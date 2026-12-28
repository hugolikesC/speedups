# Checking phase changes and edits in a machine sensor log

Run `python3 -B audit.py interval.py candidate.py` with the two reviewed source paths in that order. Both modules execute at import. The test compares each engine with an independent calculation after every operation. An exception or mismatch terminates the run with a nonzero exit status.

Each sample records a raw reading and a reset flag. The corrected reading subtracts the position modulo seven and the incoming calibration phase. The report gives the sample count, total upward movement and the first and last 96 records in order. This retains every record for all tested ranges. Concatenation adds the positive jump across the boundary exactly once and clips each end. Every grouping therefore computes the same report. Reversing two pieces can change it.

The oracle replays ranges from a separate list and calculates repetitions directly. In the phase model, startup occupies phases 0 through 12. Phases 13 through 29 then repeat. Holding one sample at its original position gives a rise of 16 on every observed transition from 29 to 13. A held reset sample instead returns to zero after the first reading. The oracle counts these jumps only between readings, excluding the step after the last one. It computes the outgoing phase separately.

## Two deterministic streams

* The ordinary stream previews overlapping windows of 181 samples with phase correction disabled. Window lengths straddle the two-tile threshold. Edits and clears test reconstruction of partial edges and complete interiors.
* The adversarial stream uses 149 samples and 30 phases. It stops discovery exactly at a cycle boundary, resumes it, then approaches the same anchor from every phase. It tests counts through 2⁶³−1, duplicate writes over an unfinished path, shared sample objects at different positions and edits spanning every block. Visiting every position for 31 steps exceeds the 4,096-edge budget. An exact repeat reply can then survive eviction of its graph. Changing that position must invalidate the reply even when the graph is gone.

Items and reports reject comparison and hashing. Checks include the exact types of nested fields, the supplied identity on empty calls and None from both mutators. Every query and repeat reply is saved and checked again after the stream.

| Stream | Queries | Repeats | Replacements | Clears | Calls per engine |
| --- | --- | --- | --- | --- | --- |
| Ordinary | 168 | 7 | 4 | 2 | 181 |
| Adversarial | 37 | 410 | 4 | 1 | 452 |

Both engines matched on these streams, including 1,244 saved replies across both engines. The test does not reach the 2,048-entry repeat reply reset or cover arbitrary transition graphs. Distinct short requests ending before a known anchor can still walk each edge again. No runtime comparison was made.
