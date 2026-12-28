# Packing queued Boolean edits while preserving every intermediate answer

A user enables a form section with a missing field, then disables it. The form starts and ends valid. Validation after each edit must report an error and then clear it. Keeping only the last setting loses that first answer. Packing successive states into the bits of an integer lets one evaluation of a rule produce both answers.

## When edits can share work

The method needs a fixed acyclic graph of binary AND, OR and XOR gates. Each queued edit assigns one input bit and specifies which nodes to read afterward. The reply includes the old input bit and every requested value in order, including duplicates. Every node must have its correct final value for the next batch, even if nobody read it.

All edits in a block must already be available. If an answer determines the next edit or triggers an immediate side effect, finish the block there. Operations that mix bit positions, such as addition with carries, would let one edit affect another.

## Building and replaying a history

`experiment.py` groups up to 32 edits at a time. Bit zero records the state after the first edit. Initially, every position repeats the entering value. When an assignment changes an input, XOR its word with a mask covering the current position and all later positions. Earlier bits stay intact. Before each assignment, the last bit still gives the input’s current value, even after repeated writes.

In the form example, the switch history is 1 then 0. The missing-field flag is 1 then 1. Bitwise AND gives error flags of 1 then 0. Since each gate reads corresponding positions independently, processing gates in dependency order preserves this property throughout the graph.

A changed node schedules its successors in a min-heap ordered by topological index. A pending flag prevents duplicate entries. Propagation stops only when every position equals the entering bit. An extra high bit marks temporary words in the state array. After extracting the requested bits, the engine restores each marked slot to its final bit.

## What the work counts mean

The scalar baseline uses the same scheduler after each edit. A packed block evaluates exactly the union of the gates reached by those scalar updates. An input that flips repeatedly contributes its outgoing edges just once per block. Each extra scalar evaluation can add at most one visit per incoming edge. With two inputs per gate, packing saves at least one evaluation per two edge visits saved.

The selector counts outgoing edges separately for first and repeat flips of each input. It packs a block of at least four edits if the repeat count reaches both the first count and the sum of edits and requested bits. Even a rejected block of that size pays for the scan. The rule can miss shared work downstream of distinct inputs.

In a synthetic transit graph, both methods first evaluated 192 gates and stored 384 successor references. Across 64 service edits and 128 requested bits, the baseline then evaluated 3,046 gates and made 3,306 edge visits. The selector packed both blocks with 342 gate evaluations and 540 edge visits. Full recomputation confirmed the ordered replies and final state.

Packing also required 64 dictionary probes, 64 suffix masks, 242 final writes and 128 bit extractions. Peak heap size grew from 23 to 128 entries. On 64 independent edits, scalar and packed replay each evaluated 64 gates. Packing raised the heap peak from one entry to 32. Gate counts alone cannot predict total cost.

## Applying the method

The programs in `trial.py` use signed integers whose sign extends the latest setting across future positions. One checks whether enabled services connect timetable events. Another checks whether either of two component pairs can supply each assembly. A third traces signal presence through a switched audio patch bay. The adverse case resends mostly unchanged settings on a small panel where scalar replay can reuse its previous output.
