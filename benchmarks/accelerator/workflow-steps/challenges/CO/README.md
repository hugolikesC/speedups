# Merging routes interleaved with isolated starts

Every other request starts on a private circuit. Between those requests, several paths successively merge. This order tests whether a solver keeps each starting offset and its signed charge separate when it reuses a shared suffix.

One case stops just before, at and after entry to a three-state circuit. Another adds side paths to a long chain and tests the last approach at 2,604 steps. A circuit with zero net charge still has large partial sums. Short dispatches cover at most two steps. A separate sparse batch leaves most states untouched.

The reference records each state until the first repetition or requested stop. It adds complete laps and the remaining prefix exactly. Independent checks double transition lengths, compare every ordered answer and use a telescoping charge formula for the binary tree.
