# Small remainders after large powers

In `odd_gap`, the 63rd powers of one million, one and negative one million sum to exactly one. A floating-point accumulator can lose the middle contribution or overflow before cancellation. Fixed-width wrapping can accidentally preserve a small answer, so `high_low` also requires the full integer 10^384 + 1.

Other cases test whether regrouping preserves signs, duplicate rows and the multiplicity of unused tables. In `unit_determinant`, the difference between a square and the product of its neighbors is one. Raising the difference to the eighth power creates 256 terms on expansion. Every term must retain the original row pairing.
