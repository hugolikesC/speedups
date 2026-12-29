# Verify a small lookup while restoring order

Jobs below 16 positions use nested maps. For larger jobs, sample a prefix and evenly spaced positions at both stages. The sample size grows with the square root of the batch size. A sample without repeats takes the direct path. Moderate repetition triggers a full distinct count. A single sampled key warrants checking that every position matches before repeating one answer.

When few distinct keys appear, compute their answers and ask itemgetter to fetch every output in order. If the sample covers the batch, reconstruction takes one dictionary lookup per position. On a miss, collect the remaining keys, compute only their answers and retry. No answer serves as a missing marker.

A new key at the last position can waste almost an entire gather before recovery. Distinct inputs also incur sampling and storage for prepared values. This approach requires total, pure callbacks and homogeneous primitive keys at each stage.
