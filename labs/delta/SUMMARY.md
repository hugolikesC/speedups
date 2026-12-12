# Sending the changes to a document

A warehouse changes quantities and storage locations in a stock list. A second system has the previous file and needs an exact copy of each revision. How many bytes have to move?

Across 16 generated inventory updates, the new files totalled 1,049,584 bytes. Fourteen updates changed four separate areas each. Two left the file untouched. The complete BDL1 patches took **2,726 bytes**. A zlib control gave each 16 KiB block the corresponding block of the previous file as a dictionary. Its framed output took 25,869 bytes. The patches saved **89.5%** against that control.

## Finding the edits

The encoder sees two byte strings without any list of edits. It first checks for a common beginning and end. A single contiguous change fits neatly between them. With four distant changes, sending the whole middle would have carried 709,601 bytes including the edge lengths.

BDL1 looks for unchanged stretches inside that middle. It checks near the position the last match predicts. Long probes help distinguish similar rows. Short probes find smaller fragments. When the spacing of edits repeats, the encoder tries the last pair of literal and copy lengths again. It verifies every proposed copy against the source bytes.

If local searches fail, the encoder builds a sparse index of the old file. It samples a regular grid and an extra marker, often a newline. The marker helps locate rows displaced by an insertion. Matches can grow in both directions. The search can miss a useful match and still reconstruct the right file.

Each patch carries 49 bytes of metadata, including lengths, two truncated SHA-256 digests and a CRC-32. The decoder checks the base, command bounds, output length and result digest. These checks catch accidental damage and offer no sender authentication. If copy instructions and literals together would cost at least as much as the target, the encoder stores the target in full.

## When it pays

Encoding the four-site batch took 1.812 ms and restoring it took 1.161 ms. Aligned zlib took 2.677 ms and 0.576 ms respectively. BDL1 encoded faster and decoded more slowly. The timings include fresh setup for each pair, including hashing the base and building any needed index.

On 11 single-site changes and five unchanged revisions, the simple splice won at 1,702 bytes against 2,058 for BDL1. The splice omits the integrity checks. On unrelated random files, the checked patches expanded the batch by 784 bytes, exactly 16 headers. Plain copying makes sense there.

## When the application knows more

An event log can keep earlier branches. Across 96 updates with 13 branch switches, a receiver holding only the latest version needed 175 appended records and 43,456 bytes. Keeping the named parents brought that down to 96 records and 27,846 bytes. Both receivers start from the same 32,849-byte checkpoint. Retention costs memory. For an ordered stream of known appends, continuous zlib over the new rows alone took 3,006 bytes in a separate linear run.

For a fixed one-MiB file, the editor knew the offsets of four 16-byte writes per update. A tree of 4,096-byte pages took 0.869 ms to build and 0.656 ms to update and encode 16 batches. Rebuilding and hashing the entire file took 10.164 ms for the updates. A specialized flat page index was faster still at 0.404 ms after 1.069 ms of setup. The indexes return reusable state. The whole-file control returns complete bytes.

## Reproduce the measurements

Use Python 3.10 or later in this directory. The example used Python 3.15.3 and zlib 1.2.12. Times are local batch medians over five rounds after one warm-up. The benchmark checks each reconstruction against the exact target bytes outside the timed loops. It measures neither peak memory nor network throughput. File access and data generation are excluded. Timing depends on the machine and its load.

```sh
python3 -B check.py
python3 -B bench.py --seed 7 --versions 96 --pairs 16 --size 65536 --page-mib 1 --rounds 5
```