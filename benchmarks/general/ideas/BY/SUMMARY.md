# Sharing one immutable result across a verified batch

Suppose a ledger contains two entries, 3 and 7. Three readers request its total. If they all request the same revision, the service can sum it once and return 10 in all three positions. Now suppose the middle reader requests a corrected ledger with entries 3 and 8. The answers must be 10, 11 and 10. Checking only the first and last requests would silently give the middle reader the wrong balance.

## What makes sharing safe

The producer wraps each revision in a fresh object and gives every request for that revision a reference to it. The wrapper holds the entire immutable input, including any options that affect the answer. Wrappers compare by object identity. Republishing unchanged data can waste a calculation but cannot produce a stale hit.

One runner processes batches sequentially using a single deterministic operation. The operation must have no observable side effects, and callers must be able to share an immutable result. A frozen wrapper around a mutable buffer breaks the guarantee. So does reading a setting that can change independently of the revision.

The runner checks the endpoints of each nonempty batch. Different endpoints immediately select direct evaluation. For matching ends in batches of three or more, the built-in tuple count must find the first revision in every position. This verifies the entire batch without comparing payloads. A mixed batch clears the cache and evaluates each job in order. An empty batch leaves the cache alone.

On the first uniform batch, the runner computes one answer and retains it with the revision. Subsequent uniform batches reuse that answer until the revision changes or the cache clears. Tuple repetition writes one reference per output position. Eviction leaves earlier replies intact, though the runner can keep a large input and result alive between calls.

## What the work counts show

The demonstration in `experiment.py` checks complete ordered replies against direct evaluation. It also compares a one-entry cache that tests the revision once per job. Both caches start empty.

In one test, 512 jobs arrived in 16 batches of 32. Each of four revisions lasted four batches. Direct evaluation made 512 calls and each cache made four. Summing 128 ledger entries per job therefore consumed 65,536 integer entries directly and 512 with either cache. The batch method read 32 endpoints, scanned 512 positions, checked its cache 16 times and filled it four times. All methods wrote 512 output positions.

Batch boundaries matter. With 16 requests for one revision followed by 16 for another in every batch, the one-entry cache made 32 calls. The batch method made all 512. A change hidden near the end of a batch can also force a full scan before direct evaluation.

In a separate test, only the first batch was uniform. In the other 15 batches, only the second-to-last request used a different revision. Count reads of request and ledger tuple entries together. With 16 integers per ledger, direct evaluation read 8,704 entries and the batch method read 8,720. At 17 integers, the counts were 9,216 and 9,201. This crossover applies to that mix and metric. It excludes dispatch, attribute access, allocation and writes.

## Where to use it

Look for existing batches with long stretches of identical requests. Creating batches from a stream adds buffering delay and one reference write per request. For cheap operations such as reading a tuple length, direct evaluation avoids a scan that saves no work on the underlying data.

The tests in `trial.py` apply the same idea to integer IDs in a fixed catalog. They total component weights for packing waves, convert palette colors to hexadecimal text for banded artwork and assemble transit notices for subscribers. The batch method builds a lookup table per job and also probes the middle ID. A detailed image supplies the adverse case. Its border and center divider can agree even when the intervening pixels differ.
