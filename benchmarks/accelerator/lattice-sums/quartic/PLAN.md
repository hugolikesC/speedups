# One more degree for rounded sums

The [original computation](../../rounded/RESULTS.md) stops at total degree three. Comparing two close, rounded lines creates a reason to go one higher. If the lines are less than one unit apart, the lower floor is either the higher floor or exactly one less. A polynomial whose first difference is the charge converts that single unit of difference into the charge itself. The polynomial gains a degree. This experiment measures the additional arithmetic before testing the whole comparison.

## Arithmetic contract

For x from zero through n−1 put y = floor((a·x+b)/d). Sum a polynomial in x and y of total degree at most four. Its 15 coefficients multiply 1, x, y, x², xy, y², x³, x²y, xy², y³, x⁴, x³y, x²y², xy³ and y⁴ in order. Use signed integers only. The internal calculation accepts n between zero and 10¹⁵, a and b with magnitudes through 4·10³⁰, d between one and 10³⁰, and coefficients of magnitude through 10¹⁶⁰. The first ten coefficients can use the earlier cubic routine.

## Selection protocol

1. Compare 24 exact methods against small direct loops, [independent interpolation and sums by residue](oracle.py), single-point differences at large n, all monomials and a set of full paired-floor calculations. Include downward and horizontal schedules, nearly integral slopes, long Euclidean chains, and signed limits. Exclude any candidate that changes the input, returns a non-integer, disagrees or fails on a valid input.
2. Use 96 jobs with seed 764107 for selection and 96 more with seed 3075409 for transfer. Each set has six shapes, 16 jobs apiece. Test small denominators, general dense weights, isolated fourth powers and mixed terms, long remainder chains, nearly flat lines, and discrete primitives of cubic charges. Include lengths 8, 200,000, 10⁹ and 10¹⁵ in every shape. Time calculation only, with imports and input preparation outside the clock. Check every answer.
3. Use seven shuffled blocks per job on Python 3.13. Reverse job and method orders on Python 3.15. Rank by the sum of per-job medians over the first 96 jobs in pass one, with ties decided in listed order. Keep the reference in the comparison and allow it to win. Publish the transfer results and individual losses. Comparing against the checker only tells us which arithmetic to try. No application claim follows from this timing.
4. Test any selected calculation separately on complete comparisons, including a simple period-based calculation wherever applicable. A tiny period can make an elementary exact alternative particularly competitive. All jobs are independent and no data from previous requests may be used.
