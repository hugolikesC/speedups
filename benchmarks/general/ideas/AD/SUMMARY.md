# Screening packed records with one byte per row

A conveyor scanner reports thousands of parcels in a batch. A dispatcher wants every scan of a few tracked parcels in arrival order. The scanner can reassign local identifiers between batches, so yesterday's index may point to the wrong rows. A temporary column can rule out rows using one byte of each identifier.

Suppose the watched ID is A7 and four consecutive rows start with B7, A2, A7 and A7. Looking for a final 7 flags the first, third and fourth rows. Comparing their full IDs rejects B7 and keeps both scans of A7. Every true match must have the watched byte. Collisions add work without changing the answer.

The method in `experiment.py` takes a stable buffer of complete, fixed-size records. Each starts with a nonempty ID of the same width as every watched key. Equality is byte for byte. The caller supplies the keys and the result holds immutable copies of complete matching rows. Duplicate keys cannot duplicate a result. A renderer selecting objects from a transform buffer or an editor extracting events for selected tracks can use the same layout. If records start as separate objects, packing them adds a cost.

## Choosing a column

For one to eight keys, the selector samples the first 256 rows. It clears a 256-byte table and marks the last byte of each watched key. A strided slice gathers the last ID byte of every sampled row. Translating the slice through the table produces a column of zeros and ones. If more than one row in sixteen passes, the selector tries the first byte of a multibyte ID.

The selector reuses accepted flags and processes subsequent blocks of at most 2,048 rows with the same table. It searches for ones in order and checks each candidate at the corresponding record boundary. If a block exceeds the density threshold, direct checking resumes at its first row before that block emits anything. Batches below 256 rows and failed samples also use direct comparisons. With more than eight keys the selector uses a set and converts each ID to a hashable byte string. The cutoffs are heuristics. Each batch starts fresh. There is no index to maintain between calls.

## What the work counts show

The synthetic test used four batches of 8,192 records. Each 32-byte record began with a 16-byte ID. Each batch had distinct IDs and four watched keys. IDs changed between batches. All four methods returned the same 16 rows totaling 512 bytes.

The set baseline converted 32,768 IDs and wrote 524,288 temporary ID bytes. Direct comparison avoided those copies and visited all 32,768 rows in Python. A scalar filter checked the last byte in a Python loop over every row and made 512 full ID tests. The column method also made 512 full tests, with 512 Python row visits. One test can compare several keys.

Native code still read one ID byte from every row. Gathering and translating wrote 32,768 bytes each. Four tables and 16 marks added 1,040 bytes for a total of 66,576 temporary byte writes. Counting scanned all flags and 532 searches covered 32,768 flag positions. Peak temporary payload was 4,352 bytes for the table, column and flags. These counts exclude object overhead, native scratch space and output copies.

## Where the filter fails

With constant first and last bytes, only four of 8,192 rows matched, yet both samples failed. The two probes added 1,544 temporary byte writes before a full direct scan. A rare result alone says little about the value of a particular column. Wide records can also require touching a separate cache line for every byte gathered.

## Applying flags to whole runs

In `trial.py` the decision is an inclusive byte range. Adjacent ones define runs. The programs clear faint pixels in an RGBA image, extract order lines for a warehouse zone and sum the energy in each high-load machine cycle. A dithered texture challenges the method with fragmented selections. Counting runs costs an extra pass even when the program falls back to processing individual records.
