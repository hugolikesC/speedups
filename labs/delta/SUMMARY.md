# Sending just the changes to a document

A warehouse updates a few quantities on a long stock list. Its reporting system already has yesterday's list. How much information must move to reproduce today's version exactly, down to the last byte?

In a local benchmark of 14 revisions with four edit sites each and two unchanged versions, the complete target files totalled 1,049,584 bytes. Our binary patches took **2,726 bytes**. An optimized zlib control that gave every 16 KiB block its own matching block of the old file as a dictionary took 25,869 bytes. The patches were **89.5% smaller** than that control. This measures encoded size on synthetic inventory data. Memory use and network throughput were outside the test.

## Where the savings come from

The byte encoder receives the before and after files. It has no list of edits. It first finds identical ends, then looks for unchanged stretches near the position expected from the last match. Long probes distinguish similar rows. Shorter probes catch unchanged fragments. For regularly spaced changes the encoder tries the last pattern of literal and copy lengths again, verifying every copy against the actual bytes.

If local searches fail, a sparse index of the base helps find moved material. A grid gives regular coverage and an extra marker, often a newline, can resynchronize rows after an insertion. The encoder extends each match in both directions and writes instructions to copy old ranges or insert new bytes. This search can miss good matches. Correctness is independent of finding the smallest patch.

Each BDL1 patch spends 49 bytes on metadata, including lengths, two shortened SHA-256 digests and a CRC-32. The decoder checks the supplied base, command bounds, final size and output digest. If the instructions would cost as much as the new file, the encoder sends the whole file inside the frame. These checks detect accidental damage. They do not authenticate a sender.

## What it costs

The 16 four-site cases took 1.812 ms to encode and 1.161 ms to restore. Aligned zlib took 2.677 ms and 0.576 ms respectively. The patch encoder was faster and its decoder was slower. Both timings include fresh per-pair setup, including base hashing and any sparse index for BDL1. The times exclude generating the data, file access and transport. An earlier version of the file must already be available.

For a single contiguous change, simply recording the unchanged edge lengths and the new middle won. This took 1,702 bytes over 11 edits and five unchanged versions, against 2,058 for the checked patches. On unrelated random files, BDL1 expanded the batch by 784 bytes, exactly 16 headers. Plain copying makes sense there.

## When the application knows more

A log writer can share immutable history across branches. On 96 updates with 13 branch switches, sending from the latest version required 175 new records and 43,456 bytes. A receiver retaining the named parents needed 96 records and 27,846 bytes. It pays for this flexibility by keeping old versions available. On an ordered append-only stream, continuous zlib on just the new rows was smaller still.

A fixed-size editor can update only affected 4,096-byte pages and their paths in a hash tree. On sixteen batches of four known 16-byte writes to a one-MiB document, creating the tree took 0.869 ms. Updating and encoding took 0.656 ms, compared with 10.164 ms when rebuilding and hashing the whole document. A specialized flat page index beat the tree here at 0.404 ms after 1.069 ms setup. Use the simplest representation that fits the edits and retention policy.

## Reproduce

Run from the directory containing this file with Python 3.10 or later. The measured run used Python 3.15.3, zlib 1.2.12 and medians over five batches after one warm-up. Timings vary with hardware and load. Every method is checked against exact target bytes before timing.

```sh
python3 check.py
python3 bench.py --seed 7 --versions 96 --pairs 16 --size 65536 --page-mib 1 --rounds 5
```
