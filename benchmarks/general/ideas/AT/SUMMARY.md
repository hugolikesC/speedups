# Sharing a bounded checkpoint grid across overlapping views

A text viewer opens a window in the middle of a record. To tell whether a comma separates fields, it needs to know whether the scanner is inside quotes. Starting at the nearest comma can give the wrong answer. Starting at the beginning repeats work every time the window moves. A checkpoint can store the quote flag, escape flag and field count together. Different windows can then share the same scan up to that point.

## What can be shared

A key identifies the entire input and its version. Each step takes the key, position and current state and produces the next state. Initialization and steps must be deterministic and free of side effects. Each saved state must contain everything needed to resume, remain immutable and occupy bounded space including objects it references.

Calls are sequential. Keys and positions are nonnegative integers below 2³¹. A request lists positions in nondecreasing order, allowing duplicates. Each occurrence gets an answer. Changing the document requires a fresh key or cache. Even a fixed input is insufficient if the computation depends on the request itself. A simulation that divides a fixed duration by the requested frame count changes its step size between previews.

## Keeping the grid small

The cache assigns each key to a lane by taking its remainder modulo four. It checks the full key on lookup. A first miss records a pending key and runs a direct sweep. A matching second miss in that lane admits the key. A different miss replaces the pending key. A one-off request pays for lookup without evicting the resident.

Each resident keeps up to 32 evenly spaced checkpoints starting at zero, plus the furthest state reached and the last state returned. The spacing starts at one and doubles as needed to fit. At position 31 the grid is full. Extending to 34 keeps the even positions through 30, resumes at 31 and saves 32 and 34. A later request for 29 can resume at 28.

To look back, start at the nearest checkpoint at or before the target. Use the last answer if it falls between them. With spacing d, replay takes at most d − 1 steps. Within a request the previous answer is always a valid starting point, so the total number of transitions cannot exceed the last requested position. This bound excludes lookup, copying and output assembly.

## What the demonstration counted

In `experiment.py`, 128 synthetic text windows returned 800 scanner states. A fresh sweep per window called the transition function 33,020 times. A cache of whole replies with least recently used eviction also made 33,020 calls. Shared checkpoints made 3,704. Both caches allowed 136 retained state references. The whole-reply cache also stored position tuples.

Across 192 motion previews returning 864 states, checkpointing used 3,932 transitions against 25,536 for a fresh sweep. Maintenance included 192 lane probes, 788 grid reads, 348 grid writes and 244 grid references released during thinning. Cheap transitions may cost less than this extra work.

A distant request can permanently widen the spacing for a resident key. Alternating keys that map to one lane may never gain admission. Identical views can favor whole replies. For 16 identical views returning 2,048 states, the whole-reply cache made 128 transitions and the grid made 1,824.

## Finding a checkpoint from the input

The offline programs in `trial.py` sample a recursively smoothed grayscale strip, report stock after deliveries and sales, and reconstruct the visible rows of a scrolling list. Each update preserves order on a bounded state interval. For a gap of at least 64 events, replay its last 16 events from both extremes. If the answers agree, every possible starting state gives that answer. Otherwise replay the entire gap from the previous known state. After two consecutive failed tests, the job stops probing. The adverse stock case pairs nearly balanced flows with ample storage so that past differences can persist.
