# Counter schedules at the signed 64-bit limit

Let H be 2⁶³ − 1 and T be 10¹⁵. Five answers fit in signed words. The other three require wider integers.

- `openingcredit` clears two pending deposits in two ticks. The last field reaches 372 × 10¹² + 36854 × 10⁶ + 775807 + 9223T = H.
- `pairedlimits` transfers 18447 between the counters every two ticks. The starting remainder brings them to H − 6 and −H − 1. One final swap and increment gives (−H − 1, H − 1).
- `matchedgrowth` preserves a difference of one, adding 2¹⁹ to both balances each tick. After 2⁴⁴ ticks they reach H and H − 1. The other three fields rotate once modulo three.
- `alternatingunit` adds each index and every second bonus. At even t the total is t²/2, reaching H + 1.
- `subsetcounts` starts empty. Pascal’s identity gives the number of k-element subsets of T items in slot k, counting from one.
- `threepostings` maps (x, y, z) to (x + 2, y − 1, z − x + 3) per period. After q periods z is 11 − q². The final step adds 4 + 2q to z and swaps the first two fields.
- `stagecarry` advances each input v to (v + 1) × 2¹⁵ − 1 in the next slot. Four transfers from seven give H.
- `opposingtotals` scales the initial difference of 32768 by 2⁴⁸, then subtracts two. The result is H − 1 despite two oversized products.

The final two pipelines clear their initial inputs after finitely many steps. The remaining schedules grow at most polynomially. The checker bounds each product and partial sum during independent matrix powering and compares short runs with literal replay.
