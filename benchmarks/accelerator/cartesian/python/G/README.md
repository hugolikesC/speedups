# Keeping correlated fields together

Each formula becomes a sum of products with one factor per participating table. A subtree reading just one table stays intact. Multiplication distributes across mixed sums, combining factors for the same table before any rows are summed. For example, a price and quantity from one row contribute their product, preserving correlations. Identical products share a signed coefficient.

Choices from different tables are independent. Summing a product therefore multiplies the sums of its local factors. An absent factor contributes the table length, including duplicates. Empty tables give zero. The solver processes smaller tables first and combines terms after each step, so cancellations can remove later work.

Python integer operators consume aligned streams of fields. Shared calculations are stored once per block, with block size adjusted to limit temporary storage. All state belongs to one call. Many distinct products can still require many local scans. Planning can dominate for tiny inputs, and large integer products increase arithmetic costs.
