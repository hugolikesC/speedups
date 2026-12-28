# One-shot mapping with a short direct path

An empty transaction returns immediately. For one or two items the function
is called inline. Other batches shorter than 16 items go straight to map.
These paths need no key table or type scan.

Longer inputs qualify for reuse only after every item passes an exact type
check against one common plain int, str or bytes type. All other inputs use
direct mapping in order, including a tuple with a single subclass or bool
at the end. The check uses type identity only. It never hashes or compares
a value before eligibility is known.

Eligible jobs use blocks of up to 1,024 positions. A constant job or block
can repeat one answer. Consecutive equal blocks can replay the preceding
reply. If a block starts with a saved key, a lookup pass can answer the
whole block. A miss discards the partial lookup without calling the function.

Otherwise, the method looks for another occurrence of either endpoint within
128 positions of that end. A match admits the block to the table. Distinct
keys are visited in first-occurrence order and missing values are computed
once. A final lookup emits every position, including repeats. A block with
no signal uses direct mapping. Each block gets a fresh decision, so an
unrelated prefix cannot disable reuse for the rest of the job.

No output value serves as a missing marker. If a callback raises StopIteration,
direct map would stop early. Comparing the result length with the known input
length detects this case and raises RuntimeError. Explicit calls translate
the same exception. Other callback errors propagate.

The local table holds at most 4,096 keys. It resets before admitting a
general block with fewer than 1,024 slots free, or before inserting one key
into a full table. Beyond output assembly, temporary storage covers a block,
its reply and its distinct keys. A reset can lose useful entries. Repetition
only in the middle can escape the endpoint check, and one repeated endpoint
can trigger unnecessary indexing. Type checks and failed lookups add work
for inexpensive callbacks and mostly distinct data.
