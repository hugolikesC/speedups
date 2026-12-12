# Exact nonsingularity of one integer matrix

Can a system of sixteen linear equations have a unique solution? Each request supplies one integer coefficient matrix. All methods return a Boolean for nonsingularity over the rationals. The immutable matrix is the only shared input. Every call builds its own working rows. No factorization or answer is retained.

## Two routes to a decision

The ordinary baseline uses pivoted Bareiss elimination. The `bareiss` generator uses the same integer recurrence and pauses after copying the matrix and after strips of up to three trailing rows. With pivot `p`, previous pivot `d` (initially 1), and multiplier `x`, each active entry `r[j]` becomes `(p*r[j] - x*row[j]) // d`.

The entries are bordered minors of the previously selected rows and columns. The two-row determinant identity gives the new minor times `d` in the numerator, so division is exact even for negative pivots. Swapping unselected rows preserves the previous minor. A missing pivot means singularity. A zero multiplier still requires scaling unless `p == d`.

The `modular` generator performs Gaussian elimination in successive small prime fields. Full rank in any field proves the integer determinant nonzero. Otherwise the product `P` of the distinct tested primes divides it. Hadamard's inequality bounds the squared determinant by the product `H²` of squared row norms. A strict `P² > H²` proves zero. Equality alone is insufficient.

Prime selection tests up to four odd candidates per block, using trial division through the integer square root. Field elimination pauses after at most four trailing rows. Initial copies, field conversion and the one-time norm calculation each touch at most 256 cells. Integer and field strips update at most 45 and 60 entries respectively. The fixed dimension matters for these bounds.

## Input regimes

Each input is a product of a lower triangular matrix and the transpose of another, with independent row and column permutations. The timed procedures receive the resulting matrix alone.

* `j-dense` uses signed entries of magnitude below 2¹⁴ and nonzero diagonals.
* `j-linked` sets the final diagonal of one factor to zero. The rank is exactly 15.
* `j-small` uses entries in −1, 0, 1 with unit diagonal magnitudes. Small minors make integer elimination competitive.

Both nonsingular cases always pass the first prime because every nonzero diagonal magnitude is less than every tested prime. Other matrices may need additional fields. Each generated entry has magnitude below 2³², so `H < 2**544`. Even 37 primes above 30,000 exceed this bound when multiplied. There is an integer fallback if the finite prime list is exhausted.

## Reproduce

Use Python 3.10 or later in this directory.

```sh
python3 -B check.py --quick
python3 -B check.py --time
```

The checks use separate rational row reduction, interrupted generators, pivot swaps and examples whose first modular tests fail despite a nonzero determinant. The full check also tests all 19,683 ternary 3 by 3 matrices against an explicit determinant expansion. The timing option runs each procedure separately and reports median CPU microseconds over seven calls. One run produced the following values.

| Input | Ordinary | Bareiss generator | Modular generator |
|---|---:|---:|---:|
| Dense | 349 | 359 | 78 |
| Linked | 358 | 366 | 2,400 |
| Small | 69 | 77 | 81 |

The modular route saved substantial arithmetic on the dense example and cost much more on the dependent one. On small integers both generators lost to the direct loop. A domain-specific implementation could try one prime and then switch to integer elimination. These measurements compare the isolated methods only.
