# Reading counts for two rolling averages

An empty replay contributes zero. Otherwise each raw visit splits n − 1 into six nonnegative gaps. Each window contributes its chosen offset and remaining lag. The other gaps count ticks before the combined window and after its endpoint. Every split specifies one visit, giving C(n + 4, 5) visits. Both remaining lags plus the first tick of the combined window give the sampled tick. Swapping those three gaps with the other three gives its complement. Mean readings per visit equal 2 × initial + growth × (n − 1).

The solver accepts up to 10¹² ticks, 1 through 48 initial probes and growth from zero through four. Up to 2,800 ticks the calculation fits unsigned 64-bit arithmetic. Larger runs cancel 120 before multiplication. Each triple of factors below 2⁴² fits 128 bits. Their product supplies the words of a fresh big integer.

Tests extrapolate independent short replays by finite differences.
