# Reusing scan results when edits shift event positions

An editor inserts three spaces at the start of a file. A field separator at character 900 moves to 903. If the scanner reaches an unchanged block with the same quote and escape flags, it can reuse the separator decisions for that block. An unmatched double quote can change how the scanner reads the entire suffix.

## What a block remembers

The implementation in `experiment.py` stores actions in a rope built on an AVL tree whose leaves hold short lists. Each node records the number of actions below it. The caller supplies the position, deletion length and replacement items. The engine locates each cut in logarithmic time using subtree lengths, repacks the boundary fragments with the new items and rejoins the tree. Surviving subtrees keep their cached results even if their positions change. Comparing two independent snapshots would require separate work to find unchanged regions.

Each node remembers one entry state, the resulting exit state and an ordered trace of events. A matching entry lets the engine skip that subtree. On a miss it scans a leaf or visits the left child and passes its exit state to the right child. A stock recount, for example, can bring two different balances back into agreement. Reuse can resume at the next unchanged subtree. Alternating entry states can evict each other because each node retains only its latest result.

Leaf traces store local offsets. Joining two traces shifts the right one by the number of actions on the left. A branch stores the offset and references to the two traces, so it need not copy their records. If only one child emitted anything, its trace passes through with the appropriate offset. A final traversal visits the left side first and writes a fresh list with current positions. Two equal events from one action still occupy two slots.

This reasoning assumes sequential execution and a fixed deterministic step with no observable side effects. Actions, states and events are immutable. Equal states must give identical behavior on every continuation. Only action indices move automatically. A formatter that treats odd lines differently must include line parity in its state.

## What the demonstration counted

The baseline scanned a flat list from the beginning each time. Each synthetic comparison below covers an initial scan of 4,096 actions and 24 scans after edits. Both methods copied the initial references. The tree also built 64 leaves and 63 branches, then executed every action to fill its cache.

For field parsing, replay made 5,702 step calls against 102,502 for the flat scan. For the same baseline count, stock shortfall detection used 6,532 calls and drawing commands used 9,352. The final state and every ordered output matched after each scan. In the field example, replay also made 613 cache probes and saved 395 summaries. The edits created 393 further nodes and wrote 2,385 temporary and 1,606 additional leaf slots.

The counts depend on the workload. Prepending a receipt to a steadily growing balance changed every later entry state. Both paths made 102,700 calls. When every action emitted two records, both paths still wrote 205,004 results. Skipping a subtree saves exactly one step call per action under it. Index maintenance, state comparisons, trace storage, output construction and releasing discarded nodes all remain costs.

## Repeated batches

A related test in `trial.py` asks for the state and cumulative event count at each batch boundary. The three programs count cartons sealed while packing kits, wall contacts during robot patrols and jobs rerouted when a worker lacks a required qualification. If the same state recurs between copies of one instruction sequence, the engine can count whole cycles arithmetically and use a saved prefix for the remainder. The count must have no effect on future decisions. Short lots in large bins challenge the method because the load can keep changing until the search budget runs out.
