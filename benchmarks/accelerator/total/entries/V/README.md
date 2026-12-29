# Sharing work at either stage

Parts 711 and 703 both map to bin 7. Even with distinct parts, preparing the bin numbers first lets the mapper format one shared sign.

Short jobs use nested maps. Larger jobs check adjacent and spaced raw keys, then check prepared keys within each group. A diverse sample with repeats prompts a full key inventory. Nearly unique groups bypass caching.

For a small sampled vocabulary, the mapper computes one answer per sampled key and tries to reconstruct the tuple by dictionary lookup. If a key is missing, it solves only the missing keys and retries. Pure, total callbacks permit this ordering. Output values never serve as keys.

A periodic input can put the same key at every sampled position while nearly all other positions differ. Then the lookup fails and the large table saves few calls. Materializing distinct prepared strings also costs memory.
