# Finding repeated values between two map stages

A packing list contains an order code and a unit count. Preparing each row extracts the count. Finishing it rounds up to trays of six. Four rows with counts 12, 13, 12 and 0 need 2, 3, 2 and 0 trays. The order codes can all differ while the two counts of 12 permit the same calculation.

## Choosing when to reuse work

The input is divided into groups of at most 4096 positions. A small sample from both ends and the interior checks for repeated inputs. A match triggers grouping only after checking that every item in the group has the same eligible type. An ordered dictionary keeps first occurrences, and looking up each original position restores the complete reply. Groups of fewer than 16 entries go directly through both functions.

For intermediate values, the first 32 lookups use actual results of prepare. If at least one in eight hits, the next lookup run doubles in length up to 512. Fewer hits halve the run toward 32. At that minimum, continued misses open gaps of direct work, doubling from 32 up to 256 positions. The direct path uses nested maps and skips all bookkeeping per value.

Earlier answers remain available across gaps and input groups. A period longer than a lookup run can therefore produce hits, and a unique prefix cannot switch off lookup for the rest of a long job. No callbacks are used just to sample costs.

## Correctness and limits

Only exact integers, strings and bytes become keys. Separate intermediate dictionaries prevent cross-type comparisons, including between bytes and text. Ineligible values pass through their stage directly. A private missing marker keeps `False` and `None` answers usable. Ordinary dictionary equality resolves hash collisions.

Preparation is lazy. Each finish runs or is resolved before the next prepare. Callback errors propagate without retry. The explicit loop converts StopIteration to RuntimeError. When map consumes that exception, a length check stops the job before any further work.

Each stage retains at most 4096 distinct keys. Inserting another intermediate key at that limit clears the three tables together. All storage is local to the call. Temporary group data is bounded and assembling the output takes linear space. A sample can miss input repeats, a period can fall into direct gaps and clearing can discard useful keys. For cheap callbacks, frequent type changes or rare repeats, the lookup overhead may outweigh the work saved.
