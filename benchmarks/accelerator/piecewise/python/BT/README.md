# Combining intervals when rate changes cancel

Each comparison supplies its initial truth and the indices where it
switches. Completing the square gives exact integer bounds using a
floor square root. Equality requires integral roots. Adjacent roots
toggle twice at their shared boundary, leaving the selection unchanged.

For degree d, each node stores the values of its currently selected
polynomial at zero through d. Branch choices stay fixed while taking
these samples. Two equal vectors identify the same polynomial. On
shorter domains the vectors cover every possible index instead.

At one index, the solver processes all changes together, children
before parents. It updates ancestors only when their input changes.
An unchanged root vector extends the current interval. Otherwise
forward differences sum the old polynomial exactly using binomial
coefficients.

Each comparison supplies at most four switches. After sorting, each
switch touches at most one ancestor path and each completed interval
costs O((d+1)²) arithmetic operations. Preparing sample vectors can
dominate very short jobs.
