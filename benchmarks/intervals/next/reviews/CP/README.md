# Auditing editable text fragments

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with
Python 3.10 or later and the two reviewed modules. The script checks both
engines against independent expected values. A failed comparison raises
an exception with the trace and operation number.

The ordinary trace edits a tabular parts report. A fragment returns its
ending column modulo the tab spacing, the rendered text and the absolute
source position of each token. The oracle expands the complete string with
the incoming indentation using the built-in tab expander. A repeated token
retains its original position. Inputs and contributions reject comparison,
hashing, iteration, truth testing and mutation.

The main adversarial trace targets a boundary at position 24. With a
requested block width of 13, the candidate uses three-token pages. A tab
at the boundary expands differently when an edit on the left changes the
incoming column. The right side can remain cached, but selecting it with
the wrong state changes the visible text. The trace crosses eight starts
with eight ends and seven initial columns before editing both sides.
Further traces exercise a partial final tree leaf, many incoming states,
an empty document and repeated writes to one position.

A compact cursor calculation checks repeat counts through 2^63 minus 1.
It returns the starting and ending columns, line wraps and total source
offsets. The oracle uses a single width product and integer division,
independent of the evaluator's decomposition of the count.

Both engines matched on 891 queries, 118 repetitions, 25 replacement
batches and four clears each. All 2,018 retained replies also matched in
value and type after the traces. These are public operation counts.
They do not measure internal cache use. A large number of incoming columns
can exhaust the space for endpoint summaries even on a short document.
The checks cover selected sequential traces with valid inputs and do
not establish correctness for every callback.
