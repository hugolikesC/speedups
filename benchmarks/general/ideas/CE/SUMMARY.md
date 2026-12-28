# Building a prefix index on the second scan

A table importer needs 64 distinct fields from 4,096 column names. It matches names without regard to case and takes the first match if a name occurs twice. The requested columns run from the 128th back to the 65th. Caching the answer for each name gives no hits. Yet every search passes through the same first 65 columns.

The importer can reuse work without knowing the next request. On the first search it examines 128 names and saves only the scan depth. On the second it examines 127 names and records the first position of each one in a dictionary. The remaining 62 requests all hit that dictionary.

## How the index grows

The operation returns the first zero-based position of a matching key or −1 for a miss. Use a fixed sequence with random access and process requests in order. The function that extracts a key must be pure and defined for every row. Keys must be hashable with stable, reflexive equality and equal hashes for equal keys. Rebuild if the data or key function changes.

A scan depth counts the rows a direct search would examine, including the matching row or the whole sequence on a miss. Keep the largest and second largest depths seen so far, starting both at zero. The second largest depth is exactly the length of the prefix reached at least twice. This follows because every search starts at the first row.

Probe the dictionary if that prefix is nonempty. A hit already gives the earliest position. On a miss, resume just beyond the indexed prefix. Through the previous maximum depth, insert each key as it is encountered, keeping its earliest position. Stop on a match. Beyond the previous maximum, scan without inserting. Update the two depths as the search advances. This takes constant bookkeeping per request and one entry per distinct key in the indexed prefix.

## What the counts mean

The demonstration in `experiment.py` charges one unit to extract a row key, including the comparison during a search, one per attempted dictionary insertion including duplicates, and one per lookup. All methods produced the same ordered answers. On the column example, direct search used 6,176 units. Indexing every column up front used 8,256. The adaptive method used 444, comprising 255 key extractions, 127 insertion attempts and 62 lookups.

For an uncapped index the model gives a worst-case guarantee. Compare with the cheaper of direct search and the best fixed prefix indexed in advance. For at least two requests on a nonempty table, let A and B be the two greatest depths and q the request count. The adaptive cost is A + 2B + q − 2. The first visits cost A, the second visits and insertions cost 2B, and lookups begin on request three.

Direct search costs at least A + B + q − 2. A nonempty fixed prefix costs two units per row to build, plus q lookups. For each of the two deepest requests the search must also scan any part beyond the prefix. This gives at least A + B + q units. The adaptive excess is therefore at most B. Since the lower bound is at least 2B, the ratio is at most 1.5.

Two misses among 4,096 events attain that limit at 12,288 units against 8,192 for direct search. Capping the prefix at 32 rows reduced the cost to 8,224 but left the tail unindexed. For 32 requests for one absent event code, answer caching used 4,129 units against 12,318 with the adaptive index. Expensive hashing, allocation and dictionary resizing can change the practical tradeoff.

## Searches from other offsets

The programs in `trial.py` resolve dependencies across package catalogs, allocate stock from lots in expiry order and locate ordered words in a transcript. The adverse case asks for two absent products before ordinary orders. These jobs store sorted positions for each key so a search can resume at a chosen offset. Each row examined by an ordinary scan permits at most one later index entry. Skipping a gap earns no credit. The first-match ratio above applies only to searches starting at the beginning.
