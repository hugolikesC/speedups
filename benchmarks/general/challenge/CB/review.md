# When identical states are too strict

Cycle replay transfers well to deterministic simulations driven by long
constant runs, including runs with silent events. Its strongest limitation
is that a short search for the **entire** state can miss a repeat in the
part that determines future actions.

Consider dispatch from zero credits and no previous worker, with weights
(17, 21, 26) for 2,048 jobs. The credits return after 64 jobs. No earlier
return is possible because 64 must divide the number of jobs times 17.
The previous worker cannot return to the initial sentinel. The submitted
64-step search therefore misses and computes all 2,048 transitions.

The competitor keeps two credit differences and the invariant total of
all three credits. It checks blocks of length `sum(weights) // gcd(*weights)`,
replaying only after the differences actually return. In this example
it executes 64 decisions and copies the winner sequence 31 times. Each
copy replaces the original entry switch with the last-to-first switch.
The full 2,048 bytes still have to be produced. Long periods and imbalanced
initial credits can prevent reuse.

For the tank, the competitor jumps to the next threshold during constant
speed and tests for cycles at pump peaks. For printing it compares the two
errors to one checkpoint over doubling windows. This trades a history
table for potentially later detection. The replay expressions may allocate
an output-sized temporary. The arithmetic shortcuts require model
knowledge. The generic approach remains useful when only a transition
function is available. Transition counts alone do not establish elapsed
speed.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later.
