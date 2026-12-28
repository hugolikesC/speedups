# Editing delimited text across cached interval boundaries

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with
two previously inspected, trusted modules. The script tests valid calls
and exits with an error if a response differs from the oracle.

The editor tracks quoted text and whether a backslash escapes the next
byte. A double quote toggles quoting unless escaped. Outside quotes, each
unescaped comma or newline contributes its absolute offset and a Boolean
indicating a newline. A repeated byte keeps its original offset. The
contribution is an ordered tuple of marks, with `None` for no marks.
Opaque, unhashable wrappers reject comparisons and other incidental uses.

The oracle uses a separate byte buffer and explicit four-state transition
tables. It checks both evaluators against chronological replay, including
exact result types and the return values of edits and clears. It rechecks
saved replies after both streams finish.

The ordinary case previews overlapping portions of a table, edits quoting
and tests repeated punctuation. The adverse case first caches coarse spans
over 33 full blocks of 37 bytes and a five-byte tail. Two separate writes
change the first span and the clipped tail before another read. This checks
that the earlier invalidation survives displacement of the last edit marker.
A quote can also change the incoming state of unchanged spans. Other calls
cross scale boundaries, rewrite one position twice and exercise cache
eviction. The extreme counts 2⁶² and 2⁶³ − 1 use only quotes and
backslashes. Both emit no marks and have period two after one visit,
so two or three visits suffice for an independent expected result.

The check covers 89 ordinary and 342 adverse calls per evaluator. It
does not establish correctness for all transition systems. Alternating
incoming states may displace useful tile entries, and reduced sampling
can miss newly popular short intervals. The audit tests answers and
makes no measurement of cache costs.
