# Using both endpoint phases to contract a balanced schedule

An integer accumulator starts at phase `h`. Each tick adds `a` and emits a high word if it reaches the base `b`, subtracting `b` on that tick. Otherwise it emits a low word. The tasks require the entire ordered byte string and a quantity that depends on the positions of the high words. A frame selected on tick 7, for example, contributes 7 to the relative index sum even if its destination repeats every three ticks.

`improved(payload)` accepts an outline of integer points, a sequence of row and group counts, or one frame job. It assumes the original valid inputs, including a nonempty point list, nonnegative rows, positive group counts, and frame parameters satisfying

```
n >= 0, b > 0, 0 <= a <= b, 0 <= h < b
1 <= lanes <= 255, 0 <= lane < lanes
```

All work starts fresh. The final answer must fit in memory.

## A finite window with no stack of trailing runs

The gap folding method observes that consecutive carries have two possible spacings. The two-word substitution method uses Euclidean division to expand words, with a separate reflected floor sum for a finite window. Here the window calculation uses both boundary phases to count whole gaps and account for their positions in the same reduction. Keeping the exit phase also allows reconstruction of the discarded suffix from just one following word.

For a window of `n` ticks let `k, e = divmod(h + n*a, b)`. These are the number of carries and the exit phase. With at least two carries and at least one low tick, write

```
b = q*a + r
h = u*a + v
e = w*a + y
```

Extend the left edge backwards by `u` low ticks to phase `v`. Remove the last `w` low ticks on the right to end at phase `y`. Both phases now lie in the range reached immediately after a carry. The resulting window consists of exactly `k` whole gaps, each ending with a carry. A gap starting at residue `s` takes `q+1` ticks when `s < r` and `q` otherwise. Its exit residue is `(s-r) mod a`. Complementing the residue to `a-1-s` gives an ordinary accumulator with base `a`, increment `r`, entrance `a-1-v` and exit `a-1-y`. The new high count is exactly `n+u-w-q*k`.

A short gap expands to `q-1` low words and one high word. A long gap prepends one more low word. The original left boundary stays inside the first expanded word, so a byte offset suffices. The original right boundary lies at the beginning of or inside the next word after the complete gaps. This follows by induction. The removed low ticks, followed by any earlier partial word, stop before the next carry finishes. At the last reduction the exit phase chooses that next word. Only its required prefix is appended.

Let `M` sum the original zero-based carry positions, and `J` sum the zero-based indices of the long gaps. The final carry is at `n-w-1`. Counting backwards with spacing `q` overestimates the sum by exactly `J`, because long gap number `i` shifts its `i` predecessors one tick earlier. Thus

```
2*M = 2*k*(n-w-1) - q*k*(k-1) - 2*J
```

The loop accumulates this expression with alternating signs. Zero, one or all carries give immediate terminal sums. Stopping before another division with just one carry prevents expansion of a gap much larger than the request.

## A local repetition can suffice

When the remainder vanishes, every gap is identical. Even with a nonzero remainder, the final contracted window can consist entirely of one word. If it ends on the boundary or the following word agrees, a rotation of that one word suffices for the requested prefix. This says nothing about the schedule beyond the window.

For `("frames", (4099, 100003, 25000, 34000, 6, 1, 0))`, the true accumulator period is 100,003 ticks. The 1,025 selected positions run from 2 through 4,098 in steps of four. One contraction finds zero long gaps. A four-byte mask and six rotating lanes require only 12 bytes of channel selection. The mask is combined with lane labels by a packed integer AND, as in the two-word method. Only the smaller of the requested length and the joint period needs this operation. The resulting pattern is repeated and cropped.

| Checked frame window | Output bytes | Mask before lane expansion | Bytes combined with lane labels |
| --- | --- | --- | --- |
| Short period | 8,195 | 3 | 15 |
| Local repetition | 4,099 | 4 | 12 |
| Long continued fraction | 1,597 | 1,597 | 1,597 |

The rival combines the full output length on all three. These counts cover the label operation only. Both methods materialize every output byte. The last example uses successive Fibonacci numbers as base and rate and gains no reduction in labeling.

## Complete schedules and their special cases

The outline and index use the two-word method's whole-period substitution and closed forms. Given positive counts `z` and `o` of low and high words, dividing `z` by `o` absorbs the quotient of low words before each high. In the other direction the quotient of high words follows each low. Each replacement preserves the expanded phase-zero sequence. The Euclidean remainder becomes the new count. A unit count finishes by a single repetition and concatenation. The final multiplicity is the greatest common divisor.

For one-byte moves, the determinant of the two word lengths and diagonal counts starts at one and stays one under those replacements. The signed length of the other word is therefore an inverse of the diagonal count modulo primitive length `p`. Centering advances the phase by `floor(p/2)`. For even `p` the cut is halfway. For odd `p` and signed inverse `d`, the cut is `(p-d)/2` for odd `d` and `-d/2` for even `d`, allowing negative slice offsets. Both represent the required rotation modulo `p`.

Opposite rounded heights sum to the minor displacement plus one at half ties. Summing those heights gives an area correction of minus the number of ties times the orientation. There is one tie per primitive of even length and none for odd length. One or two minority moves can be placed directly at the half or quarter crossings, including the reversed rounding for axial minorities.

For row count `R` and group count `G`, the endpoint remainders visit each multiple of `gcd(R,G)` below `G` equally often. Subtracting their sum gives the endpoint total `(R*(G+1)-G+gcd(R,G))//2`. Adjacent unsigned LEB128 encodings share the upper digits beyond the carry. The implementation skips a whole run of maximal base-128 digits using the trailing zero bits of the successor and handles a change in encoded width explicitly.

## Scope and checks

Euclidean steps take logarithmically many divisions in the base. Word lengths grow at least as fast as successive Fibonacci numbers during window contraction. A second complete gap must fit, bounding the short word by the requested length. The two live words and the terminal assembly therefore require linear byte space or less, with no per-level fragment list. Integer costs depend on operand width.

The full-period methods retain the rival's asymptotic bounds. On small irregular jobs the extra cases may cost more than they save. A few sparse events can favor direct marking. There is no general speed claim. The method also applies to emitting a pulse train for a lighting display with rotating channels and a fixed rational duty cycle. Variable increments or arbitrary effects at each tick break the two-word model.

Run `python3 -B check.py trial.py competitor.py` with the two inspected, trusted inputs. The checks compare complete values and nested types against independent geometry, group endpoint and frame calculations. They include both supplied seeds, all signed displacements through 30 per axis, variable-width encodings, exhaustive small phase windows, large integer boundaries, adjacent phases around a gap change and saved replies.
