# Reuse pure map results after an exact type check

A short tuple goes straight through map. For longer tuples, the first type
must be exactly str, bytes or int. A second check uses map with type and
operator.is_ to test every type against the first by identity. It stops
at the first mismatch and falls back to ordinary map. No input is hashed
or compared until the entire tuple qualifies. This also keeps booleans
separate from integers and avoids calling custom equality methods.

## Local decisions

Up to 4096 items fit in one block. Longer jobs use blocks of 2048 so a
change in repetition can affect later decisions. A constant block needs
one result. Otherwise, a few hits on saved keys can justify trying a
complete lookup. A miss abandons that attempt before invoking any callback.

Without evidence of overlap, a large block contributes short groups of
adjacent positions spaced throughout its length. If every sampled value
is distinct, the block goes through ordinary map. These probes use only
the inputs. A repeated value near the end can justify reuse even when
the beginning looks unique.

For reuse, an insertion-ordered dictionary lists exact keys in order of
first occurrence. Compute any missing results in that order and expand
them into the original positions. Membership tests distinguish missing
keys from results such as None and False. Ordinary dictionary equality
resolves hash collisions. Each direct map checks the result length because
a callback raising StopIteration can silently truncate map. That condition
raises RuntimeError, as does StopIteration during dictionary filling.

## Storage and tradeoffs

A single block uses its ordered dictionary for results. For longer jobs,
a local table carries results across blocks. Before adding keys, the
algorithm clears the table if it lacks room for the whole block. A constant
block needs room for just one key. The table holds at most 4096 distinct
keys. Apart from the output, temporary storage is bounded by the block
size and the saved results. Nothing is retained for the next job.

Expensive conversions on repeated values can justify the type scan and
lookups. Cheap functions and mostly distinct inputs may favor direct map.
Sampling can miss repetitions or trigger unnecessary dictionary work.
Clearing the table may also cause a later block to recompute earlier values.
