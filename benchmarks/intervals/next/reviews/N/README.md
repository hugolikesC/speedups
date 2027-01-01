# Checking ordered palette transformations

Run `python3 -B audit.py INTERVAL_PY CANDIDATE_PY` with the paths of two reviewed local source files. The script imports both files and requires Python 3.10 or later. A difference in an answer, type or saved reply fails the check.

The model uses a sequence of rules for a five-color palette. Each rule remaps swatches and can advance a controller. At absolute position i, the active palette starts at swatch i modulo five. The result describes the final controller state and the destination of every original swatch. Exchanging two rules can change that result.

The independent range oracle follows each swatch through the rules. For repetitions it builds the complete transition table on pairs of controller states and single swatches and squares it. Every visit uses the same absolute position. Neither oracle calls the reduction callbacks. The callbacks receive immutable objects that reject hashing, comparison and truth testing.

## Cases

- The workshop example crosses the same block boundary from many directions and ends with a clipped block. A constant remapping hides an edit in the adjacent block. Removing it has to reveal the earlier change. The check also interleaves reads, repeats, clears, duplicate edits and several edits before a refresh.
- The rotations example has a two-step cycle. Its entrance map survives a whole turn unchanged, but the next half-turn changes it. A power that repeats after squaring still depends on lower exponent bits. A replacement switches to a three-step cycle. The script exercises short walks into known paths, counts through 2⁶³ − 1 and enough positions to retire cached actions.

Each implementation receives 459 workshop requests and 902 rotation requests. The script checks replies immediately and again after later operations. These small finite palettes exercise ordering and identity reuse. They cannot establish correctness for every associative operation. A controller with a long path before any repeated state may require storing many transitions. The audit does not measure resource use.
