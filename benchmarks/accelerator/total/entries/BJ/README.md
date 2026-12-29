# One lookup for widely spaced repeats

Each stage samples a short prefix and uses consecutive stride lengths in opposite halves of the batch. This can expose repeats far apart. A distinct sample sends the stage through direct evaluation. Moderate repetition triggers a full count to identify nearly distinct large batches.

When the sample contains many repeats, the mapper resolves its distinct keys and tries one dictionary lookup per position. On a miss it resolves only unseen keys and retries. The failed lookup pass runs no callbacks.

Collecting prepared values lets the same strategy find shared work even among unique records. Calls can change order, so the method requires pure, total functions. Expected table work and storage are linear.

A batch of 64 records can give distinct intermediate keys at all 16 sampled positions and one common key everywhere else. The mapper then pays for sampling and still finishes that common key 48 times.
