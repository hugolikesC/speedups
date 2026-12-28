# Build an index from the first answers

A short single frame goes straight through the two callbacks. If every input
is equal, one value fills the reply and a ranking needs only the first k
positions. An empty job builds nothing.

For a longer job the previous ordered inputs and final values serve as a
possible index. An identical request with unchanged fields reuses its reply.
Otherwise the middle and quarter positions probe the previous tuple. If both
keys occur there and the previous frame is at most four times as long, the
processor pairs the saved keys and values in a dictionary. For example,
after computing 8, 3, 5, 2, a request for 5, 8, 3, 9 can use the first three
answers and evaluate just 9. A miss adds the actual answer. A missing middle
key on a subsequent frame drops the index.

## Within a frame

Without a working index, a frame of at least 32 items counts occurrences of
its middle key. Three or more occurrences trigger evaluation by distinct key.
A uniform frame needs one key. The actual scores then provide a second chance
to share work. Equal score sequences reuse the previous transformation, even
after field edits. The same repetition probe on at least 32 scores can build
a separate lookup for the post function. Expansion restores all positions.

## Correctness and limits

The probes only decide when to store results. Each hit uses exact equality.
Any effective field change discards the source index and blocks input replay.
Batches of more than four edits do this unconditionally. This covers changing
read branches and edits on empty frames. Only the post result for a given
score and the ranking of a given ordered result remain independent of fields.
A stable descending sort keeps earlier ties first. For one winner, the first
occurrence of the maximum suffices.

For N positions and E edits, the expected work apart from callbacks and
ranking is linear in N, E, the initial fields and the number of frames.
This assumes ordinary hashing and bounded integer costs. Sorting n positions
costs O(n log n). Tables and temporary sequences can take O(N) space in
addition to fields and replies. No job retains state for the next.

A repeated middle key can conceal many distinct keys. Sparse overlap can
waste a dictionary build, and an unrelated edit can discard useful answers.
For cheap callbacks the probes, intermediate lists and sorting can dominate.
