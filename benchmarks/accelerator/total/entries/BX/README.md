# Switching to shared results within a batch

Short jobs use nested maps. For larger jobs, two repeats in a sample trigger
input deduplication. The remaining work proceeds in blocks of 1,024 keys.

Each block runs preparation once per position. Even distinct inputs can
produce the same key. A direct block saves sampled answers for later
blocks. Two sampled positions covered by earlier answers or duplicates
activate a dictionary. Misses are grouped before calling finish. Sampling
resumes if new keys exceed three quarters of the block length.

Uniform blocks share one answer after an exact count. Identical adjacent
blocks reuse the entire reply. The final lookup preserves input order.
Callbacks must be pure and total. Each stage takes one exact key type
chosen from int, str and bytes.

Tables can take linear space. Three matching keys at the start of an
otherwise distinct block can trigger indexing the entire block to save
only two calls.
