# Detect repetition after preparation

Equal inputs must give equal prepared keys. One sample can therefore screen both stages. For larger batches the method prepares a prefix about twice the square root of the batch length. With fewer than three duplicate positions, it streams those keys and the remaining preparations through the final map without hashing raw inputs.

Otherwise the method checks for repeated raw records. Insertion order lets a raw dictionary reuse the prefix results and prepare only unseen records. A small prepared vocabulary gets a trial lookup pass. If a new key appears, only missing answers need computing. Both stages can skip building answer tables when the full batch shows little reuse.

This favors clustered keys. A periodic workload can hide reuse. With 4,096 consecutive IDs reduced modulo 257, all 128 sampled keys differ, so every finish runs. A repetitive prefix can also trigger unnecessary tables.
