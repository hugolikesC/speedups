# Long range queries between empty runs

A run of empty ranges can hide long scans from a strategy that samples the first few requests. Preparing an index for a single long request can leave little opportunity for reuse. The early, middle and late cases move the same 64 long requests among 152 empty ones, preserving the order within each group.

In `opposites`, five empty ranges precede a full scan of −2147483648, 7 and 2147483647. The sum is 6. The next three ranges must each return `(None, None, 0)`, even at a previously visited position.

The larger cases include a single spike, 96 nested ranges whose sums increase by one, and two bursts of equal width separated by 48 empty requests.
