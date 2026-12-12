# How far does the 223× result travel?

In batches of eight 512-bit pairs with distinct coefficients, the low-bit rule took 290.8 ns per decision against 760.4 ns for direct Python arithmetic. Asking the same 64 questions one at a time reversed the result. The rule took 872 ns and direct arithmetic took 831 ns. With the same threshold at 64 bits, a 63-bit probe settled every pair yet cost 293 ns against 132 ns for direct arithmetic.

## What the headline measures

The question is whether the distance D from a signed product xy to the nearest multiple of M = 2^n is at least t. The original 223× compared two ways of answering it on twelve resident 131,072-bit pairs with t = 2^47 + 39. One method bounds the product using blocks across its width. The other first checks the low bits. On the same inputs here those methods took 247.8 and 1.240 microseconds per decision, a factor of 200. All twelve probes succeeded and all answers were true.

For comparison, the baseline forms r = xy mod M with a bit mask and tests t ≤ r ≤ M − t. It builds the mask and bounds once per call. The table uses the same small threshold and batches of eight. Each cell divides direct CPU time by the rule's CPU time. Values below one favor direct arithmetic.

| Bits | Shared x | Varying x | Varying x with generation |
| ---: | ---: | ---: | ---: |
| 64 | 0.82× | 0.82× | 0.95× |
| 512 | 2.98× | 2.61× | 1.51× |
| 4,096 | 75.8× | 57.3× | 9.30× |
| 16,384 | 690× | 517× | 31.0× |

The first two timing columns regroup the same 64 signed pairs. Sharing x lets the rule extract its low bits once per call. The last column charges for generating fresh operands too. It uses new requests each round. No method caches answers.

## Why low bits work

Write H = M/2. For 0 < t ≤ H, let g be the smaller of t and H − t + 1. Both multiples of M and their midpoints are multiples of 2^k for k < n. The distance to the nearest multiple of 2^k therefore bounds both D and H − D from below. If this lower bound reaches g, accept when g = t and reject otherwise. The extra one protects equality. For a fixed odd x and uniform low 64 bits of y, only 2g − 1 residues fail this screen when g ≤ 2^63. At the headline threshold that is about one in 65,536.

## When to use it

Use direct arithmetic below 512 bits. For single pairs, the rule broke even around 768 bits and won by 1.9× at 1,024 bits. Below 2,048 bits it also goes direct when the first coefficient fits in 32 bits. Even this dispatch has a price. With 16-bit coefficients at 512 bits, the rule took 178 ns against 146 ns direct.

For larger batches near either endpoint, try 64 bits when g fits in 48 bits and 128 otherwise. A nonzero miss at 64 bits gets one wider try. A zero residue lets the rule count trailing zeros to distinguish a multiple, a midpoint and everything else. Uncertain cases use a full product below 4,096 bits and the block method with full fallback at or above that cutoff. The policy needs no advance estimate of the hit rate.

The input distribution matters. At 512 bits, forcing all products to be 1 in magnitude modulo 2^64 made a single 64-bit probe plus fallback cost 1,000 ns against 727 ns direct. Starting at 128 bits took 301 ns and the retry rule took 548 ns. Forcing both probes to miss pushed the rule to 1,199 ns against 748 ns direct. A mixed grid with eight distances of exactly one and 56 successful probes still gave 1.85×.

Thresholds matter too. At H − 2^34 the 4,096-bit rule rejected all 64 pairs and beat direct arithmetic by 50.9×. At floor(H/3) neither short probe could decide. The rule took 8.86 microseconds, close to the original block method's 8.64. The remaining 2× gain over direct multiplication comes from the blocks.

## Reproduce

Run `python3 -B transfer.py --check` and `python3 -B transfer.py --raw > run.csv` beside `modular.py`. The recorded run used CPython 3.15.0 on arm64 macOS and six rotated rounds per method. Medians include request setup and result lists. Check the crossover on your own inputs.