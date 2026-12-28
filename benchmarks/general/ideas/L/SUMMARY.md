# Skipping pipeline stages with integer validity intervals

A card reserves 12 pixels for padding and allows three lines for a 600-pixel title. At a card width of 612 pixels, the title fits on one line. From 312 through 611 it takes two. The card height is 44 pixels plus 18 per line. Resizing from 350 to 351 keeps the height at 80. At 311 the height rises to 98 and the row below may move.

## What makes an old answer valid

Start with integer inputs and a fixed acyclic pipeline. Each stage is a pure deterministic function of immutable constants and earlier channels. It must always return an integer. Every changing input goes through the reader, including branch selectors. Equal integers must be interchangeable. Hidden state, side effects and dependence on call counts would invalidate the argument.

The reader records which integer values would preserve each observation. An exact read gives a single point. A lower-bound test gives a half-line. Floor division into buckets of positive width gives the inclusive range of integers in the observed bucket. Intersect the ranges for repeated reads of one channel.

If all these intervals still hold, the first observation repeats. Determinism forces the same next read with the same arguments. Induction along the executed path gives the same answer. Crossing a boundary means the stage needs checking. Two different paths can give the same answer.

## Finding affected stages

The caller supplies all source edits for each batch. Check exact readers whenever their input changes. For multiple interval readers of a channel, store upper limits in one min-heap and negated lower limits in another. On an increase, only upper limits can fail. Pop limits below the new value and verify that each subscription is still current. Once the smallest remaining limit holds, the others hold too. A decrease uses the opposite heap.

Queue affected stages once each in topological order so all possible inputs have settled before a stage runs. Refresh its subscriptions even if its output stays equal. For example, a selector can switch between two sources that both hold 5. The next change to the newly selected source must reach the selector. Only changed outputs can trigger further work.

## What the counters show

In `experiment.py`, a synthetic layout with 144 titles in 48 rows starts with 384 stage calls and 793 reads. The index records 671 dependencies and 196 heap entries. Across the next 96 batches, full recomputation makes 36,864 stage calls. Tracking which inputs were read and stopping at equal outputs takes 14,174 calls. Testing intervals takes 412 calls with either a linear search or heaps. All variants return the same 18,432 integers in order during those updates.

The linear scan makes 14,183 visits and the index makes 513. Each visit counts an exact reader, an interval tested in a scan or an inspected heap root. Index maintenance includes 1,648 checks of old and new dependencies, 104 endpoint pushes and 58 pops. Heap operations can take logarithmic work. Stale entries occasionally require a linear rebuild. Discovering edits from snapshots and returning long answer lists can dominate the cost.

When a replenishment target alternates between 800 and 1,600, the index makes all 43,872 calls of the direct method across 96 batches and adds 42,678 endpoint pushes and pops. The counts are specific to these traces. Look for many readers with few boundary crossings.

## A static variation

For fixed step functions of a single integer, all breakpoints may be known. Sort the changes, combine those at the same point and save the group totals for each interval. One binary search selects a complete report. The programs in `trial.py` query scheduled power by zone, column heights as text cards resize, and supplier costs per kit at different order sizes. An adverse restocking case produces many carton thresholds for few queries. Saving a vector at every threshold can consume more work and memory than the queries justify.
