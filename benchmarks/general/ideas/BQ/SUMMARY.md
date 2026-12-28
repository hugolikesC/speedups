# Summing daily balances from a verified repeating pattern

A warehouse ships three units a day and receives 6, 5, 2, 0, 0, 4 and 3 units on successive days. Starting with 200 units, it ends the week with 199. Those seven closing balances add up to 1,409 stock-days. Repeat the deliveries and the next week contributes 1,402 stock-days. The second week starts one unit lower, and that gap persists. Multiplying the first week's total would miss this drift.

## What one period tells us

In `experiment.py`, each byte of an immutable frame records one receipt. Subtract a fixed integer shipment after each receipt and add the closing balance to a running total. Negative balances represent backorders. Return the final balance and the total for the frame. An empty frame preserves the balance and contributes zero.

The caller suggests a positive period p. The default policy requires room for two copies and at least 128 bytes beyond the first copy. It compares the first and last pairs of bytes spaced p positions apart. If both match, a native prefix comparison checks the interior against a shifted view of the same bytes. Every byte after the first period must equal the one p places earlier. This proves repetition through any partial final copy. A mismatch sends the entire frame to the direct calculation.

Suppose one period changes the balance by D and contributes A stock-days from a zero start. Starting at x adds x to every closing balance, so the contribution becomes A + p × x. Across q copies, the starting balances form an arithmetic progression. Their sum is q × x + D × q × (q − 1)/2. Multiply that sum by p and add q × A to get the total for all complete copies.

If r days remain, split the first period after day r. Save the change and total at that point before finishing the period. These values describe the tail from zero. Its actual starting balance is x + q × D, so add r times that balance to the saved total. This accounts for the tail without a separate pass over it.

## What the checks counted

The stock example used 7,171 bytes covering 1,024 weeks and three days. Both methods returned a closing balance of −820 and a total of −2,226,076 stock-days. The direct calculation consumed 21,513 items across three operations. One sums receipts, one produces cumulative receipts and one sums those cumulative values. The starting balance and shipments enter through arithmetic outside the loops.

After verification, the same operations consumed 21 items. The check covered 7,164 byte pairs. The method used four views without copying the payload. A change to the penultimate byte left both edge checks intact. The only mismatch was at the last interior pair, so the method also consumed all 21,513 items.

A period check can require more work than the operation it replaces. For total receipts alone, direct summation consumed 7,171 items. Forcing verification took seven sum inputs and 7,164 pairs. The default skips verification for this query. These counts describe logical inputs. Native comparisons and integer additions can have different costs.

## Applications and limits

The method needs no warm-up or persistent index. Each frame pays for its own checks. Verification remains linear in frame length, and integer costs grow with the number of bits. Clipping stock at zero would invalidate the arithmetic progression. A caller that needs every daily balance still has to materialize that output.

In `trial.py`, the search leaves 64 bytes at each end for irregular edges. It looks for the first recurrence of a 32-byte sample within 512 positions and verifies the proposed period before using it. Motor commands repeat between ramps, with velocity drift affecting displacement. For a tiled image strip, the program multiplies one tile's color counts and adds the border counts. Blank forms require checking line widths across joins between copies. An adverse image case changes one pixel inside a repeated region to test the cost of rejecting an apparent match.
