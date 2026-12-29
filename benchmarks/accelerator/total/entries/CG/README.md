# Share finished values before expanding a batch

Total callbacks and homogeneous primitive keys allow reordering. When
a sample from both ends contains repeats, the mapper prepares one copy
of a verified cycle or groups irregular repeats with a dictionary.

A distinct prepared prefix triggers streaming through the final function.
For a uniform prefix the mapper checks subsequent blocks while counting
equal values. If all agree, one finished value fills the entire result.

Other repeated intermediates use a verified cycle or another dictionary.
The mapper assigns finished values to input keys before restoring the
original order. It never hashes a final answer.

A distinct prefix can hide later repetition. With 4096 distinct inputs,
the first 256 prepared values might differ while all remaining values
repeat the first. The streaming path then makes every final call.
