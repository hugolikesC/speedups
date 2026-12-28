# Reconsider repetition within one batch

Short inputs go straight to map. Before comparing or hashing a single key on any longer input, the function checks the exact type of every item. Anything outside a uniform tuple of plain integers, strings or bytes takes the direct path. A mixed tuple ending with a Boolean therefore gets one call per position, even when all earlier keys are equal integers.

For eligible inputs each window of up to 512 positions gets a fresh decision. An exact repeat of the previous window reuses its values. Otherwise the first recurrence of the leading key suggests a possible period. The entire overlap must agree at that distance. For example, a sequence of marker numbers cycling from 0 through 36 can cross window boundaries. If the next cycle matches the end of the preceding window, the corresponding output suffix supplies that cycle. Repetition and a final partial copy produce the ordered answer.

For irregular windows, short consecutive samples at the start, middle and end complement two different strides. If at least one twelfth of the sampled positions repeat within the sample or appeared in the previous sample, the window uses a job-local least recently used cache. The sample selects a strategy only. A hit still requires equal keys, including for structured integers with colliding hashes. No sample invokes the callback.

New values are evaluated in input order. Partial output from map indicates a callback raised StopIteration and becomes a RuntimeError. Other callback failures propagate.

The cache holds at most 3,072 keys. The preceding and current windows each hold at most 512, and the samples use keys from those windows. Temporary storage is bounded apart from the output list and final tuple. The type pass and window checks cost extra work for cheap conversions. Sparse repeats can evade the samples, and a regular stride can exaggerate reuse. Changing key sets may fill the cache without paying back its setup.
