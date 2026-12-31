# Skipping lines on a repeating bulletin

Words occupy at least four pixels and gaps three. A 320-pixel line holds at most 46 words. On longer bulletins every cycle crosses the end from the last 46 positions.

Short skips advance directly. Sparse requests and small bulletins use individual traces, detecting repeats in those final positions. With n words, n steps guarantee reaching a cycle. For such long walks, cache the distance and signed charge to a common point on each cycle.

For mixed walks, sliding the start preserves a fitting suffix. Line ends advance monotonically, so predecessors form one circular run. Store its first position and find siblings by adjacency. A descending pass finds each word’s next wrapping start. Following these links identifies one edge to cut per cycle.

Traverse each tree backwards. Ancestors give destinations and prefix differences give charges. Beyond the cut, add whole and partial laps. Expected time and space are linear in words plus requests.
