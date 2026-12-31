# Independent ranges inside nested sums

An inner loop may skip its immediate predecessor and still depend on a much earlier coordinate. The eight examples include a free axis used only in the expression, an unused axis that multiplies the answer, and two independent triangles that merge in the last bound. One singleton axis empties a later range even though every bound has a nonzero coefficient.

The expected sums use gap counting, binomial identities, reflection and telescoping. For example, swapping two triangles cancels a signed product while preserving the number of visits to the last loop.

Run `python3 -IBS -bb check.py`. For each of seven large cases the checker shifts the large constants together and simulates small instances. Each sum to an affine stop raises total polynomial degree by at most one. Consequently at most eleven consecutive samples determine the exact answer by forward differences.
