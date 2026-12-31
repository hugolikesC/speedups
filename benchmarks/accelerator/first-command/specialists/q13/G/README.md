# Squared height error from stock lots

Every base fits every post and every desk. For each population, the solver counts individual pieces and sums their signed errors and squared errors. Each lot contributes according to its quantity, even when another lot has identical measurements.

For a base error b and a post error p, the square of their sum is b² + 2bp + p². Across all choices the mixed term factors into twice the product of the two signed sums. Combining the resulting rise with the desk drop reverses the mixed term's sign. This preserves the total in square millimeters.

Small tables accumulate these three numbers directly. Larger tables group quantities by error before multiplying. The jig bias and manufacturing spread bound deviations to three millimeters for bases and desks and five for posts. Wider tolerances would require resizing the bins. Work grows linearly with lot count and storage stays constant.
