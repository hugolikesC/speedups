# A queue cursor one record past the start can defeat export sharing

The occurrence directory can skip whole blocks when a request asks for a late rank. It can also return the same immutable tuple for repeated exports of a complete queue. The practical limit in this audit was the cost of assembling identical replies after a small change to the starting rank.

## A dashboard with a saved cursor

A dashboard opens a queue at a saved offset and requests every remaining record. It then tries 31 different page capacities at that offset. The first capacity fits the remaining records exactly and each successive capacity adds one. All 32 requests are distinct and have equal answers. The input contains 4,096 records, with 2,048 for the selected queue at alternating positions. Each intervening record belongs to its own queue. Record values repeat.

The audit counted each live page tuple once by object identity and summed its length. These are positions holding record references in the retained replies. The count excludes the outer tuple, record objects, temporary storage and index construction. Sharing is optional under the contract.

| Offset | Distinct page tuples | Retained record positions | Positions with suffix reuse |
| ---: | ---: | ---: | ---: |
| 0 | 1 | 2,048 | 2,048 |
| 1 | 32 | 65,504 | 2,047 |
| 128 | 32 | 61,440 | 1,920 |

At offsets 0 and 1 the first request triggers grouping of all 2,049 queues. At zero the whole frozen group serves as the answer. At one the code takes a fresh slice for each request. At 128 the first request opens a private directory. The eight blocks each supply 256 matches. After skipping the first 128 matches, the implementation gathers the remaining 1,920 records again on every call to the page routine, even though the directory already knows their positions.

For Q such requests with L remaining records, these two nonzero offsets can retain Q times L record positions in addition to the outer Q references. Looking up identical request arguments would miss every reuse opportunity in this test.

## A bounded change

Once an unbounded request returns a tuple for one label and offset, that tuple contains every remaining match in order. A subsequent finite request at the same cursor takes a prefix. Any capacity at least the tuple length can return that tuple unchanged. A positive finite request that returns fewer records than requested also proves exhaustion. A zero capacity alone proves nothing.

The demonstration in `audit.py` evaluates the first unbounded request with the submitted implementation and serves the rest of that cursor's run from its answer. The saturated case retains L record positions and Q outer references. A practical implementation could keep just the most recent certified suffix and consult it before both the directory and grouped paths. This needs no advance knowledge of future requests. It applies equally to a filtered table viewer with adjustable page sizes over a fixed snapshot.

A different offset, changed source or different filter invalidates this simple rule. Shorter prefixes still require their own slices. The demonstration deliberately starts with an unbounded request. Forcing a full export on a shallow workload would add work. In a separate control with capacities 1 through 32 at offset zero, the initial shared prefix of 128 records already contains 64 matches. There is no need to inspect the rest.

## Correctness checks

Run `audit.py` with the original module and then the proposed module as arguments. A separate reference builds lines byte by byte and filters the complete parallel column afresh for each gap or page. Both implementations matched it on 375 line jobs, 130 gap jobs and 74 page jobs, totaling 21,066 requests. The audit compared recursive types, values and order, then rechecked 17 saved replies after other calls. No discrepancy was found in this bounded set.

The small cases enumerate every sequence of up to five bytes over a three-byte alphabet for lines, up to six binary events for gaps and up to five binary queue labels for pages. Larger cases straddle the line split and block boundaries, mix saved ticks with later ranks, cross an overlapping private directory and shared prefix, and include empty requests, absent labels, zero counts and very large ranks. Inserting unrelated records between every pair of source items preserved the gap and page answers. The checks measure retained structure and correctness only.
