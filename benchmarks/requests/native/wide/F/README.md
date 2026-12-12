# Reference answers for wide conditional queries

Call `validate((initial, count, compute, frames))` to get a list of plain tuples, one per frame. Every edit takes effect before the first request in its frame. Empty request tuples still apply edits. Duplicate questions keep their positions. The validator checks the complete input structure before replay and works on a copy of the inputs.

The scalar and callback contract follows `benchmarks/requests/H/audit.py`. The following limits apply to this wide study.

- The sample is a plain tuple. The initial tuple and the number of possible questions each cover 1,100–16,384 slots. The frame list contains 64–160 pairs of an edit dict and a request tuple. All containers must be exact built-ins.
- Each frame has 0–256 requests, totaling 1,800–20,000 including duplicates. There is no separate minimum on distinct questions reached.
- Indices and counts are plain integers. Input values, edits and answers are plain integers from −10¹⁸ to 10¹⁸ inclusive, strings or bytes of length at most 2,048, or `None`. Subclasses and booleans are excluded.

The callback `compute(q, read, ask)` can read any input or ask a strictly smaller question. Each frame starts with an empty memo. A first visit uses one of the stream’s 80,000 allowed question and frame pairs, including nested calls. Repeated visits in that frame cost no additional pairs.

Each memo entry holds the answer and its longest selected path in calls, counting the question itself. On a hit, that full height must fit in the caller’s remaining depth allowance. This catches paths longer than 24 even if all children ran earlier as separate requests.

Run `python3 -B -bb check.py` with Python 3.10 or newer. Validation covers reached paths only. It assumes a pure, deterministic callback that neither mutates inputs nor retains the access functions. It cannot certify those properties or the realism of a generator.
