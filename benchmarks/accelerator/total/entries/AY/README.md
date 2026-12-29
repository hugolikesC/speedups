# Finding a repeated suffix before building a lookup

The same decision runs on raw inputs and on prepared values. Sequences shorter than eight use direct mapping. Longer uniform sequences need one evaluation. Endpoint counts and a small sample of longer sequences guide grouping. When the first key is unique, the earliest occurrence of a repeated last key suggests where a suffix begins. A reverse search handles a repeated prefix.

A dictionary lists distinct keys in insertion order. When at least a quarter of positions repeat, zip and update pair the keys with their transformed values. Mapping dictionary lookup over the original positions restores every occurrence. The bulk operations avoid a Python loop per record. Expected work and storage are linear for ordinary hashes.

Unique endpoints can hide a repetitive middle. With distinct long strings sharing a prefix, identity followed by length saves no calls and adds comparisons and intermediate storage.
