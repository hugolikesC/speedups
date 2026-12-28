# Pack the surviving positions of an interval script

A batch export often applies many adjustments to the same set of positions. A later reset can make earlier work irrelevant on part of that set. The implementation in `improved.py` first determines which positions still need a base value, then packs repeated arithmetic on those positions into integer fields. A long chain gathers and scatters its values once.

For example, suppose an edit affects positions 0 through 9, followed by an adjustment to positions 2 through 7. Final replacements at 0, 1, 8 and 9 leave both earlier edits acting on exactly the same six positions. If the first edit resets prices from the initial table, the two prices can be calculated in one visit per position, preserving both roundings. Equal original endpoints are unnecessary.

## When the shortcut applies

Call `improved((kind, initial, steps))` with immutable tuples of initial values and instructions. Each instruction `(lo, hi, old, u, v)` acts from `lo` up to but excluding `hi`. For quotes and formatting, a true `old` selects the current value and false selects the initial value. Quotes multiply by the rate, round to cents and add a fee. Formatting surrounds a string with a prefix and suffix. For paint, `old` is the weight on the previous pixel and zero replaces it with a shade computed at its absolute position.

Only the final tuple is observable. There are no neighbor reads, side effects, failures or intermediate replies. The same model could apply to recalibrating an array of sensor readings after repeated gain adjustments and per-channel replacement readings.

## Reverse selection and forward replay

The original reverse coverage analysis uses bit masks to clip writes. The competing reverse pruning method uses a sorted list of positions and saves a slice per surviving instruction. This implementation adopts the sorted list and the competitor's reset pairing. It resolves resets immediately and saves a common position vector for a batch of dependent instructions.

While scanning backwards, the live list contains exactly the positions with no later reset. A pair of binary searches selects an interval of ranks in this list. Consecutive equal endpoints within a batch reuse the same selection. When a reset supplies the base values, the engine removes those positions from consideration. An untouched position starts at its initial value. Replaying the saved instructions forwards therefore executes precisely the dependencies after each position's last reset.

A reset can absorb the next quote adjustment or string wrapper if their surviving ranks coincide. Further consecutive wrappers on equal ranks join all prefixes in reverse order and all suffixes in forward order. This avoids repeatedly copying growing strings.

Within a batch the list of live positions is fixed. Instructions need only their rank limits and parameters. A batch covering very distant, sparse targets saves separate slices if those slices contain fewer positions than the enclosing vector. Numeric packing is attempted for at least 96 selected updates, at least four per gathered position on average, and at least one third of the possible instruction and position pairs. These thresholds are heuristics.

## Why the packed arithmetic is exact

The arithmetic uses the established technique of SIMD within a register, extended to Python integers. A repeated unit field represents one in each lane. Scalar multiplication and addition act independently when each resulting coefficient fits its field. After a right shift, masking keeps the low result bits and rejects bits coming from the next lane. Only the selected ranks are replaced. Each batch uses an explicit little-endian layout.

**Pixels.** Pack absolute coordinates alongside grayscale values in 16-bit or 32-bit fields. For each selected range, evaluate the linear ramp at the first and last selected coordinates. If both lie between 0 and 65535, every selected coordinate does too. Use the span mask on both the coordinate and unit fields before forming the ramp. Even with a negative slope or intercept, exact integer addition gives the sum of the nonnegative ramp coefficients at their field offsets. Shifting by eight gives the shade. For pixel and shade at most 255 and weights summing to 256, the biased blend is at most `255 * 256 + 128`. It fits 16 bits before the second shift.

**Quotes.** Use 64-bit fields for nonnegative prices below `2**19`, with nonnegative integer rates and fees. A running maximum bounds every lane, including lanes outside the current selection. Replace the rate divided by 1000 with `ceil(rate * 2**29 / 1000) / 2**29`. Multiplication by the price adds an error between zero and strictly less than `2**19 / 2**29`, which is less than one thousandth. Add the fee and half a cent exactly. The unapproximated quantity is a multiple of one thousandth, so the upward error cannot change its floor. The checked price bound keeps the scaled numerator below `2**48`. After shifting by 29, the next lane cannot affect the low 19 bits.

If a bound fails, scalar replay starts from the original batch inputs. The packed path writes nothing back before successful completion.

## Checked work and limits

Run `check.py` with the original module and the competing module as its two arguments. The checks compared complete tuples, element types and order across all five implementations on 212 jobs. They include both visible seeds, generated scripts, rounding boundaries, negative values, late bound failures, fragmented ranges and adversarial reset orders.

Each table entry gives seed 1 followed by seed 2. Direct counts every position update. Bases count surviving resets. Paired counts dependent updates handled during a reset. The final two columns count dependent updates handled later.

| Job | Direct | Bases | Paired | Packed | Other |
| --- | --- | --- | --- | --- | --- |
| Paint | 6658 / 8345 | 344 / 393 | 0 / 0 | 559 / 479 | 6 / 6 |
| Quotes | 8763 / 8910 | 188 / 190 | 148 / 138 | 0 / 0 | 0 / 0 |
| Formatting | 8028 / 7284 | 538 / 498 | 275 / 225 | 0 / 0 | 0 / 0 |
| Scattered fees | 5088 / 5997 | 17 / 17 | 0 / 0 | 4610 / 5437 | 0 / 0 |

The paint batches gathered 31 and 24 positions for 26 and 30 packed instructions. The fee batches gathered 171 and 173 for 30 and 35 instructions. Arithmetic spans whole vectors, including inactive fields. In the fee jobs this means 5130 and 6055 field slots, more than the competitor's forward position counts. The potential benefit is fewer Python loop iterations. In the two reset-heavy jobs the rival already pairs all the same adjustments.

Preparation allocates a position list and output, and pays for binary searches and deletions. A retiring prefix advances a cursor. A short surviving prefix can slide right. Repeated middle deletions can still move quadratically many references. Removing the middle position repeatedly from 512 entries shifts 65280 suffix entries. Saved storage includes instruction descriptors and gathered vectors as well as the output. Packing, checking bounds, wide integer operations, conversion, scatter and final tuple construction all cost work. A late fallback pays for both attempted packing and scalar replay. Small scripts or sparse changes can favor the direct loop. The counts establish no elapsed time advantage.
