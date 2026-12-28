# Checking temporary paths and cyclic repeats

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py`
with the two reviewed modules. A disagreement raises an exception. The
arguments select trusted Python files that the audit imports and executes.

The ordinary case lays out words on a 48-column printer. A word that
would cross the margin starts on the next line. Filling a line exactly
moves the cursor to the next line. Each result includes the final column,
word count, line advances, sum of vertical positions after each word and
the first and last transitions with absolute offsets.

The join shifts every position in the second part by the first part's
line advances. This makes order observable. The oracle independently
weights each advance by the number of positions it affects. Opaque items
and summaries reject comparison, hashing and iteration. The audit checks
the built-in types inside each summary and checks retained replies again
after releasing both engines.

The adversarial case first takes eight steps from state 4. This gives a
temporary midpoint at 8. Requests from another branch stop at or beyond
the midpoint, exhaust the temporary extension and cross its limit.
Later requests establish permanent routes and revisit shorter walks.
Two offsets share the same item. Duplicate edits replace only one of
them, followed by another repeat before and after clearing the caches.

For this graph, after 48 steps all cycles have length 1, 3 or 17.
The oracle uses a common period of 51, checks the return state and sums
the arithmetic progression of weights for each recurring step. This
checks counts through 2^63 − 1 without depending on the chosen cycle origin.

The final case visits 206 separate positions with 40-step walks on a
48-state cycle. The candidate's accounting gives 83 entries per new
position, crossing its 16,384-entry limit on position 198 in visit order.
Revisiting the first position checks the answer after expected eviction.
Frequent eviction could erase reuse even when answers remain correct.

The three cases passed 850 operations per engine, including 824 ordered
replies. The tests cover selected graphs and valid calls. They do not
establish correctness for every state graph or measure memory usage.
