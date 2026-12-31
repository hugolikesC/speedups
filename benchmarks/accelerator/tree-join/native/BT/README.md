# Grouped joins with one hash map per subtree

Visit tables in reverse index order so every child finishes before its parent. Each child sends a standard Rust HashMap keyed by its join column. Each entry holds a count of matching subtree choices and the sum of their weight products.

Fixing one parent row makes the child choices independent. Multiply their counts to count combinations. By distributivity, multiplying their sums and the parent weight gives the combined contribution. A missing key excludes the row. A zero sum still contributes its count. Adding rows separately preserves duplicates.

The root groups by the requested label and sorts the resulting entries. No full join is materialized. Each map reserves space for its table’s row count, which can waste memory with repeated keys. Child maps are dropped after contraction. The 128-bit arithmetic relies on the supplied bound of 2^120 for intermediate counts and sums of absolute products.
