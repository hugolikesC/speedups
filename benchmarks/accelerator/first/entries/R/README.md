# Direct evaluation with optional duplicate suppression

Call `run(score, post, k, payload)` once per job. The payload contains the
initial field pairs and a sequence of batches. Each batch supplies field
replacements and a tuple of integer keys. With no initial fields the score
takes just a key. Otherwise it also receives a field reader. Both stages
must be pure and total. Zero k returns every final value in order. Positive
k returns the top k positions, with earlier positions winning ties.

## When a lookup earns its setup

An identical batch can replay its reply if no field changed. A constant
batch needs one evaluation for a full answer. Its ranking follows from
position order alone. Other batches under 128 positions use direct calls.

On larger batches, each stage samples up to 24 evenly spaced input values.
The second stage samples real scores already computed for this batch. This
can find repeated work even when every original key is new. Sampling calls
neither callback.

Two duplicate observations trigger an initially empty dictionary. A bulk
lookup through `itemgetter` fills each missing entry on demand. If at
least half the distinct sample values also appeared in the prior sample,
the stage can reuse an existing table or build one from its previous
input and output vectors. The previous vectors and table have size checks
to limit setup when a batch shrinks. Otherwise the stage maps directly.

## Exactness and limits

Samples choose a method only. Every answer comes from the actual key
under the current fields. The first effective field change discards the
score lookup and whole reply, even if it touches an unused field. Post
results remain valid by exact raw value. No reader is retained between
score calls and all state ends with the job.

Ranking normally uses a stable descending sort. For small k and a post
table of at most eight entries, its values cover every current band.
Searching the current output from left to right in descending band order
preserves duplicates and skips obsolete bands. Each search resumes after
its prior match, so there are at most eight passes.

With ordinary dictionary costs, mapping uses linear work and extra space
bounded by the largest batch, plus fields and returned replies. A full
sort adds O(n log n) work. Large fresh inputs still pay for two samples
and the intermediate vector. Periodic inputs may repeat only at sampled
positions, or only between them. The former can build an unhelpful table
and the latter can miss useful sharing. Reordering can also hide overlap.

Run `python3 -B -bb check.py` for hand examples and seeded differential
checks against independent per-position evaluation and full sorting.
