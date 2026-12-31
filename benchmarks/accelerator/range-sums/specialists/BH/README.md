# Summing three-line wrap costs

Subtract one code from each line and take the unused suffix as a fourth part. Every ordered split of n−3 into four nonnegative parts occurs once, giving C(n,3) wraps. For n below three the answer is zero.

Let x and y be adjacent parts among the first three. Swapping them cancels the linear label term. Across all splits, x sums to C(n,4). Both xy and C(x,2) sum to C(n,5). Marking one code in x divides that part in two, leaving five parts of unmarked codes. Marking two codes, together or in separate parts, leaves six. Thus each squared difference sums to 2C(n+1,5).

The specialist reads the label width and pitch from the first gap. It adds C(n,3) squared label widths and 4C(n+1,5) squared pitches using a fixed number of integer operations. Bit lengths grow with n. This derivation requires the given three nonempty lines and uniform pitch.
