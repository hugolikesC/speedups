# Summing four-corner fixture errors

This specialist accepts the fixed expression for four inventories in order of pocket depths, bases, shims and wear plates. Each row gives four aligned corners. At each corner subtract depth from base plus shim plus wear. Square that error and add across all four corners and all assemblies. The solver assumes this expression without inspecting its syntax.

For an inventory X, let S(X) be its vector of four column sums and Q(X) the sum of squares of all entries. For every possible pair x and y from inventories of sizes m and n, the vectors x + y sum to n S(X) + m S(Y). Their squared lengths sum to n Q(X) + m Q(Y) + 2 S(X) · S(Y). Subtraction reverses the cross term.

Apply these identities to base minus depth and shim plus wear, then add the two resulting groups. Each physical row contributes once to its inventory statistics. This takes constant extra space and assumes every pairing is allowed.
