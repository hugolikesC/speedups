# Updating polynomial costs only at predicate switches

Completing the square turns a quadratic inequality into integer bounds. A strict test reduces the squared limit by one. Equality requires an exact square and integral roots. Adjacent roots cancel their shared switch.

Each arithmetic node stores its polynomial evaluated at a power of two B. Bound the sum of absolute coefficients using addition for either sum or difference, multiplication for products and maximum for choices. Choose B greater than four times the root bound. Every coefficient of a difference between root polynomials then fits a signed digit. Ordinary integer arithmetic evaluates the tree, and rounding to the nearest multiple of B extracts successive digits.

A switch updates ancestors until a value stays unchanged. At each boundary add the old polynomial’s prefix sum minus the new one’s. Adding the final polynomial’s full sum completes the telescoping calculation.

For S switches, depth D and N nodes, work takes O(N + S log(S+1) + SD) arithmetic operations. Large packed integers can be costly.
