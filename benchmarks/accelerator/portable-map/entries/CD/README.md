# Index a batch only when repeats appear

Short tuples go straight to the callback. For a longer tuple, a single pass checks that every element has the same exact type and that the type is int, str or bytes. The checks compare type objects by identity. Mixed inputs, subclasses and other objects take the direct path without comparing or hashing any input keys. A short result from map signals that the callback raised StopIteration and produces a RuntimeError.

The eligible path examines blocks of up to 2,048 positions. A sample of at most 32 neighboring pairs looks for repeats within the block or overlap with recent keys. Sampling never calls the function. A block that looks new goes through map without building a dictionary of all its keys.

When two successive samples overlap, the loop can index the preceding direct block using its existing answers. This lets an initially distinct block serve a later copy. Repeated blocks can use a table lookup throughout. After a miss the loop gathers distinct keys in insertion order, computes only the missing answers and expands by the original positions. A failed lookup attempt calls no application code. Full dictionary equality handles collisions, and every value including None and False is a valid answer.

One job owns one table, cleared before an update would exceed 4,096 distinct keys. The loop also uses temporary block storage, the preceding direct block and output space proportional to the result length. No state survives a call.

Expensive conversions with repeated keys can benefit even after a long distinct prefix. Regular sampling can overlook repeats or overstate them. A switch back to direct work discards the table. The type pass, sampling, hashing and output assembly can outweigh cheap callbacks. Long keys and frequent hash collisions can also make a dictionary costly.
