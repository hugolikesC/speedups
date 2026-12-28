# When to combine byte lookup tables across several outputs

A camera pipeline stretches a sensor reading, applies a response curve and inverts the result. Three color tables then turn that value into red, green and blue intensities. A direct implementation makes six passes over each image. It already shares the first three passes across all channels. Removing the last shared pass requires changing all three color tables.

## Two decisions about reuse

Each stage is an immutable byte table with one entry for every possible byte. To combine two stages, look up each entry of the first table in the second. If one maps 40 to 70 and the next maps 70 to 12, the combined table maps 40 to 12. Repeating this for all 256 byte values covers every possible input. The same table works on later images even when every pixel changes.

The caller supplies the common stages in order and a separate table for each output. The plan counts incoming bytes across calls, including the current buffer. Once the count exceeds 256, it combines the common stages into one. Each combination translates 256 table entries and eliminates one pass over the input.

For three outputs, the plan combines the shared table with each color table once the count exceeds 768 bytes. It then drops the common stage. Even one channel left unchanged would still need the shared pass. In general, the threshold is 256 times the number of outputs. Both decisions can occur on the first call.

These thresholds compare work in bytes. For each decision, the passes it removes have so far processed at most as many bytes as the table construction will process. The plan pays each construction cost once. It cannot know how many buffers remain.

## What the demonstration counted

The checks in `experiment.py` compare complete outputs in order. They count the length of the input to each translation, including translations used to build tables. For eight 4,096-byte sensor buffers, the direct baseline translated 196,608 bytes in 48 calls. The plan translated 98,304 image bytes and 1,280 table bytes, totaling 99,584 bytes across 29 calls. These counts exclude table reads, allocation and interpreter overhead.

With four output fields for each event code, the direct baseline translated 5,125 bytes for one 1,025-byte buffer. The plan translated 5,124 bytes in eight calls. The direct baseline made five. Splitting that same volume into 1,024 bytes followed by one byte raised the plan's total to 6,148 bytes. The plan paid for the shared pass over the first 1,024 bytes, then built four tables to avoid that pass on one byte.

## Operating limits

The implementation accepts 1 to 64 common stages and 1 to 64 outputs. It retains at most 32 KiB of table data between calls, plus object overhead. It stores no previous buffers. Each nonempty call checks whether a shared stage remains. After the last change, the counter stops growing. The caller still receives every output in order, including duplicates. Empty input gives an empty buffer for each output.

Each input byte must produce exactly one output byte independently of its neighbors. This fits fixed-width text cleanup and classification of event codes. Variable-length encoding and rules that depend on prior characters need different machinery.

## Reuse within one job

In `trial.py`, two output tables can share a result when they agree on every code that reaches them. For long inputs, a sample suggests likely codes. A deletion pass over the full input removes those codes and exposes every value the sample missed. Search also includes every query byte. The resulting set is exact even if sampling misses a rare symbol.

The tests render an indexed sprite under animated palettes, locate part numbers under alternative separator rules and list depots used by delivery plans. The adverse case recolors a small image with many distinct codes and unrelated palettes. If all tables differ on the observed codes, grouping adds work without eliminating any render passes.
