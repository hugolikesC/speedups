# Exact capture ring totals

A recorder measures five captures in 4 KiB blocks. Before each rotation, short jobs read the newest two, full jobs read all five and the archiver copies the oldest. Neither meter affects incoming sizes.

The specialist runs up to five ticks directly. By then every original capture has left. Each slot holds a scheduled arrival at a fixed distance behind the current phase. A whole period therefore restores the same five sizes, even for a four-tick schedule.

The remaining ticks split into whole periods and a tail. Running the tail first gives the final buffers and part of one period’s read totals. A scratch copy finishes that period. The routine scales its totals and adds the opening and tail reads.

The routine uses constant storage and at most thirteen updates. Each update charges at most 17 replay reads of 32,768 blocks each. Larger meter totals use arbitrary precision after a signed range check. This shortcut assumes the generator’s fixed rotation and nonnegative counts.
