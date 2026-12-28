# Skipping repeated transitions in deterministic byte streams

A packing line receives kits of four items weighing 3, 2, 1 and 2 units. One byte encodes each weight. Each carton holds 13 units. If the next item will not fit, the packer records the current fill and starts a new carton with that item. With 8 units already packed, the next three kits leave successive fills of 3, 11 and 8. Along the way, the packer closes cartons at 13 and 11 units, wasting 2 units of space.

The input repeats every four bytes. The packing cycle takes twelve. Once the packer returns to 8, each further copy of those twelve bytes adds 2 to the waste total and emits the same two fills in order. A generic loop can discover this cycle as it runs.

## What makes replay exact

The caller supplies an immutable byte string, an initial state and a pure, deterministic step that accepts every valid state and byte. Each step returns the next state, a signed integer increment and an output fragment. The caller gets the final state, the exact sum of increments and all output bytes in order.

States must be immutable. Equal states must behave identically on any possible continuation. Any position, counter or prior output that affects future decisions belongs in the state. The step cannot read the running total or output buffer or have observable side effects.

Save the state, input position, total and output length. If the state returns to the saved value, the intervening input defines a cycle. Starting from that value, the same bytes must reproduce the same changes. Induction extends this guarantee to any number of exact copies. Multiply the observed increment by the copy count and append the recorded output once per copy.

## Finding a cycle

In `experiment.py`, the loop probes a full 256-byte frame by looking for its first 16 bytes again at offsets 1 through 16. The first match suggests a stride for sampling state. A miss or a short final frame triggers ordinary processing.

The loop runs up to 16 strides normally. It replaces its single checkpoint after 0, 1, 3, 7 and 15 strides, comparing state after each stride. All warm-up steps contribute to the result. If the search fails, the loop finishes the frame and processes up to three more frames directly.

When the state recurs, the loop compares the full cycle with upcoming input. It doubles the comparison size up to 1,024 bytes and halves it near a mismatch or short tail. Only verified copies are skipped. No checkpoint survives the call.

## Work observed on synthetic inputs

The baseline calls the step once per byte. The demonstration checked that final states, totals and complete outputs agreed. The carton test started with 2 units, processed 4,096 kits and ended with a 4-unit item. The baseline made 16,385 calls. The second loop made 41 calls and replayed 2,724 of 2,730 output bytes. It required one seed search, ten state comparisons, four checkpoint saves and 29 prefix checks spanning 16,344 bytes. It built 2,280 bytes of verification patterns and 2,726 bytes of temporary output.

A counter that advances on every byte and emits a marker only at 1,001 has no recurring state. Both loops made all 16,384 calls on identical input bytes. A separate expansion case took one callback against 8,192 direct calls and still wrote 524,288 output bytes. The total work saved must cover discovery, equality checks, copying and replay.

## Transfer to other loops

`trial.py` applies the same rule to chunks and keeps up to 16 hashable states. It compares replay with a direct loop and a cache keyed by starting state and 128-byte block. A relay filter counts active samples and emits switch edges. A carton planner packs recurring product kits. A printer converts flat fills and stripes into dots while carrying fractional brightness between pixels. Its adverse input mixes noise with flat regions of odd brightness. A constant odd increment takes 256 pixels to restore the carry, beyond the 128 pixels covered by 16 strides of eight.
