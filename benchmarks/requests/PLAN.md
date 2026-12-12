# Which questions need new answers?

A function can read fields or ask for the answer to another question. Its next read can depend on an earlier answer. The client knows the edits and the questions it needs now. There is no graph supplied to the evaluator. A single function is the entire calculation description.

The [prior graph study](../graph-edits/PLAN.md) required a fixed graph and fixed outputs. Here we test a more flexible model. The evaluation function is pure and deterministic. It can ask questions with lower indices and read any input. Its only changing information comes from the read and ask callbacks. Values are exact integers from −10¹⁸ through 10¹⁸, strings, bytes or None. The longest active stack has at most 24 calculations. All input replacements take effect before the first request in a frame. Complete ordered tuples of answers are required, including duplicates.

## Comparison

Every method can reuse answers to shared questions within a single frame. Include two direct implementations using a fresh mapping or an indexed list for each requested frame. Neither pays to discover dependencies. A is a straightforward incremental method that invalidates cached dependents when an input changes. B through F use other strategies for dependency tracking, validation and scheduling. All methods receive the same Python function. They can only see edits and requests for the current frame. A correct answer can be required long after the preceding request for that question.

Include setup, processing edits, discovering dependencies, all answers and releasing the engine. Retain all answer tuples until after the clock stops. Exclude imports, generation and verification. Count actual calls to the calculation separately. Do not time wrapped callbacks. Use one warm pass and eight balanced rounds per stream with the [same schedule](../sequence_trials.py) as the fixed graph study. Require the same PYTHONHASHSEED of 280173. Check complete values, types, inputs and saved source fingerprints. Audit branch changes, unused requests, large values and late reactivation separately. Keep a reproducer and disclose any error found during the comparison. An error in the final test precludes a success claim for that candidate.

## Selection

Freeze the method files before opening any workload. Use two streams from each family I through M with seed 753469 for development. Select the lowest sum of whole-stream medians among A through F on CPython 3.13. Break exact ties alphabetically. Publish that choice before opening N through S. Use two streams per test family and two seeds, 613939 and 928817, to give 24 held-back streams. Retain that choice for the secondary CPython 3.15 comparison. Report ratios of sums against the faster direct method per stream, A, the best fixed candidate and the best candidate in hindsight per stream. Give individual wins and losses. Distinguish the six application families from repeated inputs within each family.
