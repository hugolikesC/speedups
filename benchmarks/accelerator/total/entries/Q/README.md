# Finding distant copies before caching

For sequences of at least 32 keys, choose the largest power of two q at most the square root of the length. Sample the first 2q keys and every qth position thereafter. Any disjoint copy of that prefix contains two sampled positions regardless of alignment. Two duplicate occurrences trigger reuse.

A verified period lets us tile one block of results, including any partial tail. Otherwise a dictionary groups repeated inputs, and a fresh functools.cache shares finish results across repeated prepared keys. Each stage decides independently. Homogeneous keys and pure callbacks make equal keys interchangeable.

Distinct records still incur sampling and intermediate storage. Three identical leading scores followed by distinct new scores can trigger a linear cache to save just two cheap calls. Sampling can also miss reuse. In one check, all 930 occurrences of one score fall between sampled positions. All 1,024 finish calls run.
