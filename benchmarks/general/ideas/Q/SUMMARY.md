# When to build a reverse index in an update pipeline

A factory buys bolts in packs of four. Raising demand from nine bolts to ten still requires three packs. The system must remember the new demand. It can stop there because the packing and shipping stages see the same order. At thirteen bolts the order grows to four packs. Finding every downstream calculation affected by that extra pack is where an index can help.

## Keep exact totals

In `experiment.py` each stage has fixed links from input slots to destinations. Each link contributes its input value times an integer weight. A first pass visits every link, computes every output and saves two integers per destination, the sum and the output. For a batch of source edits, multiply each input difference by its link weights. Combine changes at each destination before evaluating it. Opposite changes can cancel. Pass on only outputs that changed.

Every reply is a complete tuple in slot order. An unchanged tuple can be reused. Exact integer addition makes the order of visits irrelevant. Each output must be a pure function of its slot and sum. Floating-point rounding, hidden inputs or observable callback order can invalidate the argument. Rebuild the pipeline if its wiring, weights or functions change.

## Decide as changes arrive

A scan tests all E links. A reverse index groups them into N lists, one per input. If k inputs change and they own D links, using the index costs k list reads and D link visits. Both routes pay one dispatch. Building and eventually releasing the index costs 2N + 4E units. Each list is created and released. Each link incurs a read, a list lookup, an append and a reference release.

Start by scanning. If all inputs change or k reaches E, always scan and skip counting. Otherwise, each scan adds E − k − D to the missed savings if positive. For a new batch, D is still unknown. Build when past missed savings plus E − k, the largest possible saving on this batch, reach the index cost. Once built, check list lengths and scan whenever k + D reaches E.

The model also charges one decision per nonempty stage update and one unit per active link counted or list length checked. Under these charges the online rule costs at most twice the least routing cost with perfect foresight and free decisions. The comparison allows one permanent index per layout and no shared memory limit. Stages using the same link tuple and input width share one decision. Common setup, arithmetic, callbacks and output copies lie outside this guarantee.

## What the examples show

In a ten-stage simulation of service outages, 40 single changes, 40 repeated assignments and 80 empty updates followed the initial snapshot. All ten stages received changes. Only one index was built. Routing cost 20,004 units against 42,746 for scanning at every reached stage and 34,960 for building all ten indexes at setup. Every ordered result matched a fresh calculation.

The same update pattern on a nine-stage image filter used 44,822 link visits including setup and index building, against 426,400 for scans. Building all three indexes at setup had the lowest routing charge among the three policies. A single input controlling every link can make counting pure overhead. Across eight such edits the online charge was 4,112 against 2,056 for scans. An index built on the last edit may never pay for itself.

## Applying the idea to byte streams

The programs in `trial.py` keep groups of bytes fixed while changing the value assigned to each code. Count a changed code in each group once and store the nonzero frequencies. Multiplying those counts by later value changes updates the group totals. The programs redraw a grayscale thumbnail after palette edits, recompute aligned archive offsets after record size changes and rank services after log filter changes. A separate test changes a different filter every time. The implementation switches to full histograms on the 33rd distinct changed code. This threshold is a heuristic.
