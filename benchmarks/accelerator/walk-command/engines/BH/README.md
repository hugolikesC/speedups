# Departure totals from reverse trees

Requests through eight steps use a bounded trace that stops at the first repeat. Sparse batches can extend this to 64 steps when the combined comparison budget fits one graph pass. Self loops use multiplication.

For longer requests, each forward discovery either reaches a previous path or closes one new cycle. Removing the incoming cycle edge at each cycle vertex leaves a reverse tree. An iterative traversal keeps its current path in depth order. A request ending inside that path takes its ancestor by index and subtracts the two costs to the root. Otherwise the answer combines the tail, complete laps and a residual arc from cycle prefixes.

Every simple path or lap costs at most 200 billion in magnitude. Products use signed 64-bit arithmetic only when the step bound guarantees safety. Larger totals use independent big integers.

Work and storage are linear in states plus requests. One indexed request can still discover a long chain. Keeping one result alive may retain the output arrays.
