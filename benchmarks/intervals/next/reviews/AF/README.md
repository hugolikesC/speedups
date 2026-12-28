# Editable text layout audit

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with
reviewed modules. The script passes the same calls to both evaluators and
checks each against a separate oracle. An exception or a failed comparison
stops the run. The script prints the operation number and arguments on a
result mismatch through the assertion message.

A 23-column editor reports the final column, word and letter counts,
line breaks, first and last source positions that caused breaks, and
the sum of the break positions within the requested sequence. Joining
two summaries must advance the right side's break positions by the left
word count. The ordinary oracle lays out literal words with spaces.

The repeated-word test uses division to count full lines and an arithmetic
progression to locate breaks. Short cases also use literal layout.
Increasing, shrinking and repeating counts exercise reuse of whole cycles
with different partial tails. The test visits all 24 incoming columns,
changes the repeated word and includes the maximum 63-bit count.

A stateless preview returns every visible token in order. Hidden tokens
can produce an empty contribution even for a nonempty range. Repeated
edits move from the first block to an interior block and then to a
single-token final block. Visible entries on both sides expose stale
summaries. Four-block and five-block edits straddle the invalidation
threshold for 13 blocks. Another 144 distinct windows stress reply eviction.

Each evaluator received 310 queries, 102 repetitions, 66 replacements and
6 clears. Both agreed with the oracles. All 824 saved query and repetition
replies were checked again after releasing the evaluators. Values reject
equality tests and hashing.

This covers a finite sequence of valid calls. It does not bound memory
for large contributions. Cycling among more than 16 starting states at
one position can repeatedly discard trajectories, even when individual
transitions remain cached.
