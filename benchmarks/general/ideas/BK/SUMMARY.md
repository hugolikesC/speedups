# Reusing a packed scan result after insertions and deletions

Insert a hash sign at the start of a line. A simple lexer now treats the rest of that line as a comment. At the newline it returns to the same state as before. The next line starts one byte later, but its input and starting state are unchanged. An editor can reuse every remaining lexical state if it keeps each one aligned with the input byte that produced it.

## Keeping the two sequences aligned

The scan starts from a fixed state. Each step takes the current state and one input byte, then emits its new state as a byte. That output doubles as a checkpoint. The transition must be deterministic and free of side effects. The byte must capture everything that can affect the rest of the scan. Two rounded readings can look equal while their underlying accumulators differ. A rule based on absolute row parity also needs parity in the checkpoint.

Store the input and output in two byte arrays with a gap at the same position. The gap is spare capacity for edits. Before replacing a range, save the states just before the range and just after it. At the start of the input use the initial state. For a length change, move the surviving bytes between the gap and the edit in both arrays. Place the gap after the insertion. Equal-length replacements leave the gap in place. Edits arrive one at a time and must fit the allocated capacity.

Scan the inserted bytes from the first saved state. Compare the resulting state with the second saved state. If they differ, recompute the unchanged suffix in groups. Start with one byte and quadruple the group size after each check. Cut a group short at the gap or the end. Compare each group’s new final state with the old one saved before overwriting it. A match proves that the next input byte will produce the same state. Repeating this argument covers the entire remaining suffix. Checking only at group boundaries can repeat work but cannot change the answer.

## Where the work goes

The dense baseline in `experiment.py` keeps the valid prefix and rescans everything from the edit onward. Both methods start with 4,096 tokens and capacity for 4,160. Each initializes 8,320 bytes, copies the input, runs 4,096 transitions and exports the first complete result. That totals 20,608 byte writes per method before edits. Every result was checked against a fresh bytewise scan.

Each of three synthetic examples uses 64 nearby edits, including 48 length changes. The baseline runs 196,639 transitions per example. With the gap and checkpoints, the lexer runs 449, a stock ledger with a storage limit runs 394, and an integer smoothing filter runs 1,740. A newline resets the lexer. Hitting a storage limit can erase a prior difference in stock. Rounding an average can bring two filter states together.

For the lexer, the baseline moves 147,400 input bytes. The gap moves 4,146 bytes per array. Including inserted bytes, state updates and all 262,160 bytes of immutable snapshots, the baseline writes 606,295 bytes after setup and the combined method writes 270,997. These counts describe explicit writes in the examples. They exclude interpreter bookkeeping and hardware effects. Every full snapshot still requires work proportional to its length.

Distance and persistence can defeat reuse. Over 64 edits alternating between opposite ends of a stock log, the gap method writes 917,680 bytes against 524,448 for the baseline. A correction that changes every later balance requires a full suffix scan plus the state comparisons.

## When states stay different

The follow-up in `trial.py` asks whether each old output byte maps to one new byte across all possible suffix effects. Three programs track completion weekdays after task edits, tile orientations after local turns and reflections, and duty rosters after handovers. The adverse program lowers an early sensor peak. Later samples hidden by that peak can now produce several different outputs for the same old byte, forcing a rescan.
