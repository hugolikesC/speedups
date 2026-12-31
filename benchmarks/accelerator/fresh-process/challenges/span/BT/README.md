# One exception on descending plateaus

A nonincreasing sequence lets a range query take both extrema from its endpoints. One changed interior reading can invalidate that shortcut even when the endpoints agree.

In `fringe_dip`, the first 4,055 readings all equal 2,147,483,647. Extending that prefix by two readings adds −2,147,483,647 and then 2,147,483,647. Both prefixes have identical endpoints and sums, yet their minima differ.

Six examples each have a partner made by reversing the readings, replacing each value x with −1 − x and reflecting the ranges. This exchanges peaks and dips while preserving both signed limits. Tiny cases cover every half-open range. Larger cases move one boundary across the exception. The checks compare reflected answers using direct slices and verify that restoring the changed reading recovers descending order.
