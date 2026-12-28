# Dispatch ordered rows to waiting requests

`improved((kind, rows, queries))` returns the complete tuple of answers in request order, or breadth-first discovery order for dependencies. Each call owns its state. Rows and queries are fixed tuples. Keys are strings or integers. Stock and demand are positive, offsets are nonnegative and word sequences are tuples. Timestamps are carried through unchanged.

The scan-funded prefix index and its demand-driven rival both discover rows for individual lookups. Here the main index runs in the other direction. Its keys identify requests that can use the next row. One forward scan can serve many requests, even when they arrive in a different order from their answers. This is a hash join with per-key state. The three jobs differ in what can wait together and when a key can be forgotten.

## Consume a row once

For picking, build a FIFO queue for each requested product by linking orders in reverse. Each node stores an output slot, residual demand, partial picks and a link to the next order. A lot feeds the head first. A surplus passes to later orders for that product. A shortage leaves the head pending. Stop when all queues empty and otherwise report unfinished orders at the end of the table.

For example, lots of 4 and 3 units for the same product and orders of 2, 4 and 2 units give picks of 2 from lot zero, then 2 from each lot, then 1 from lot one with 1 unfilled. Interleaving orders for other products cannot change any of those allocations. Each product sees exactly its own original order and lot order. This proves equivalence to advancing a separate cursor for each product.

With ordinary dictionary costs, Q orders, S examined rows and P pick fragments cost O(Q + S + P) including setup and output. There are Q queue nodes and up to P fragments. A single order spanning lots needs a mutable list. The common single-lot result can be written directly.

The checks include 24 distinct absent products against 257 lots. The following counts follow from the loops for that input.

| Method | Work on the lot keys |
|---|---|
| Direct scans | 6,168 row comparisons |
| Reverse stacks | 257 row visits and 257 position appends |
| Scan-funded prefix | 514 row visits and 257 position appends |
| Projected column with list search | 257 projected keys and 6,168 searched positions |
| Pending orders | 257 dictionary probes during the scan, plus 24 order registrations and 24 unfinished orders |

These operations have different costs. With few products, native list searches can beat a Python loop. The queues also require the order batch up front.

## Advance each search at most once per row

Transcript searches register at their starting offsets. Between consecutive offsets the scan skips ahead if nobody is waiting. On a word match, detach its entire waiting list before advancing any search. This lets one row serve several searches while preventing two consecutive copies of a word in one search from using the same row. Each next word is eligible immediately after its predecessor, so induction gives the earliest subsequence. Only finished searches write a timestamp tuple.

There is also a bound on how late a match can help. With N rows and L words left, the next match must occur before N − L + 1. Keep an upper bound on that exclusive limit over all live searches. Enlarge it on activation and increase it by one per row that advances any search. Since each search consumes at most one word per row, this bound stays safe even when a large group advances. Retiring searches can leave it loose. At the bound every current search must fail, and future starts can still activate normally.

For example, take 257 rows with keys 0 through 256. One search needs 257 copies of key 1 starting at zero. Another needs 250 and 251 starting at 250. Row zero rules out the first search by length. Only rows 250 and 251 remain to be read. The rival's demand-driven postings scan reaches all 257 rows looking for a second copy of key 1.

For A distinct eligible starts, ordering the buckets by integer sort or dense traversal costs O(min(N, A log(A + 1))). Dense traversal probes offsets without reading table keys. Add O(Q + S + M) for setup, S row visits and M successful word advances including failed prefixes. There are no successor searches. Space can reach O(Q + M). In the late-failure check, 48 searches can hold 95 timestamps each before all fail. Processing one query at a time with a postings index needs only one such partial answer.

## Preserve discoveries that can arrive late

Dependency edges can introduce a request for any earlier declaration. Retain the rival's first-declaration dictionary and combine it with the waiting state. The sole awaited name has a pending marker. A dictionary insertion with a default row position therefore both preserves earlier declarations and recognizes the pending name. Retiring it permanently suppresses cycles and duplicate roots.

A FIFO of entire child tuples preserves exactly the order of the flattened breadth-first queue. In the dense graph check, 40 declarations each supply 160 child references after 160 roots. The queue holds 41 tuple references in place of 6,560 individual name references. Both algorithms still inspect all 6,560 names and discover 40 rows. This changes queue storage, with no asymptotic reduction in graph traversal time. A long first miss can still store an entire irrelevant catalog.

## Transfer and checks

The same waiting lists can match ordered machine events against many test procedures with different starting records. This needs a fixed event order, known activation points and independent searches. Arbitrary retroactive lookups require retained history, as in dependency discovery.

Run `python3 -B check.py trial.py competitor.py` with the inspected sources. It compares nested values and types against direct scans, including both supplied seeds, exhaustive tiny cases and stored replies. In 2,102 jobs the new implementation agreed throughout. The independent projected-column method had one type difference on a positive fractional order. After supplying 0.5 units from 1.5, it returned integer zero for the residual where subtraction produced floating-point zero. The checker prints all comparison discrepancies and exits unsuccessfully on an incorrect reference example or improved reply.
