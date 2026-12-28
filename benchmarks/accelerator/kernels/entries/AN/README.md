# Choosing which reads to track before evaluating a frame

A stream alternates between a working set and scans of unrelated items. The kernel uses the current frame to decide which results can survive. A watched calculation that will be discarded can read the current dictionary directly. There is no need to collect dependencies, update a reverse index or remove those registrations later.

## Admission and eviction

The kernel keeps separate credit records for source keys and inputs to the postprocessing step. Each bank has the requested capacity. A source hit returns the final value and bypasses both functions. Only re-evaluated sources create demand at the second bank. The kernel can choose source admission before evaluation because the input keys are already known. It determines post admission afterward from the intermediate values actually requested.

A returning key earns two credits. A new key repeated in its first frame earns one. A frame spends at most one credit per absent key, and only when the union of residents and demand exceeds capacity. Thus one large scan cannot exhaust two credits. Two sets represent the credit levels. On a contested frame the old two-credit set moves to one credit, and returning residents replenish their credits.

Repeated keys in the current frame get first choice of space. If too many repeat, their current frequencies decide. Remaining places go to returning keys, then idle residents with two and one credits in that order, then new singletons and any remaining residents. Ties within a tier can use any order. These choices affect future work only.

## Correctness

All replacements take effect before evaluation. An actual field change revokes every cached value whose trace included that field. The kernel removes all reverse links for each revoked value. Repeated reads produce one link per field and key. An invalidated key may retain admission credit, which carries no answer.

If no field on the old trace changed, the first read returns its old value. Inductively the same branch selects each later read and obtains the same result. Determinism also covers a calculation with no reads. After a route changes, the kernel installs the new trace even if the final value stays equal. The post cache needs no field invalidation since its input fully determines its output.

The frame computes each missing key once. It then looks up every original position, preserving duplicates. Stable descending sorting of increasing positions preserves the smaller position first on ties. For one winner the first maximum suffices. An ordered reply is retained only if its entire input fits and every key is resident. If those inputs recur, equal final values allow reuse of the whole reply, including a ranking. Only the first consecutive repeat needs to replenish source credits because no new source keys compete during that run. Capacity zero keeps only the field values across calls.

## Costs and limits

For n items, capacity C and F fields, the number of live persistent entries is O(F + C + D), where D counts the retained key-to-field links, at most C times F. A field's set can keep storage for its peak number of listeners. Temporary frame data can add O(n + C) entries. These bounds count objects, excluding the sizes of individual integers and names.

Under ordinary hashing, an update to an unused field needs only dictionary operations. Revocation visits the affected links and removes the corresponding traces. A contested frame can inspect both the current demand and all residents. Choosing among excess repeated keys can take O(n log(C + 1)) work. Comparing ordered inputs can require a full scan. A fresh ranking with multiple winners can cost O(n log n).

In a checked example with six slots, six hot keys appear twice in different orders, followed by two disjoint scans of 40 keys each and another visit to the hot group. These five frames need 86 score evaluations. Only six require tracing. Each score reads a route once and its selected field twice, so 18 of 258 reads use the tracing callback. A third consecutive scan can displace the group. Repeated newcomers can also displace old keys immediately.

The transferable shortcut is to separate admission from computation whenever a complete frame is available. It depends on pure callbacks and a fixed field snapshot during each frame. On short requests, cheap scores or workloads with frequent broad changes, counting repetitions and maintaining credit sets can outweigh the avoided work.

Run `python3 -B check.py` to compare complete current and retained answers against direct evaluation. Checks include empty frames, arbitrary-size integers, no-op and unused changes, equal-output rerouting, changing order, both ranking modes, capacity bounds and reverse-index consistency.
