# Updating a cost tree at branch changes

Completing the square and taking an integer square root gives the first and last integer between quadratic roots, including endpoints. Test those indices and their successors to catch sign changes and isolated equalities. A linear test needs only the floor of its root and the next index.

Each node stores its polynomial evaluated at one power of two. Bound the sum of absolute coefficients by adding bounds for sums and differences, multiplying for products and taking the larger branch bound. The radix exceeds four times the root bound. Signed digits therefore recover even differences of successive polynomials exactly.

At each transition, update children before parents and stop propagation at unchanged values. Add the old polynomial’s prefix minus the new prefix, then the final polynomial’s full sum. Integer power sums handle degrees through eight.

For N nodes, E switches and depth D, work is O(N + E log(E+1) + ED) integer operations. Wide digits and dormant branches can add overhead.
