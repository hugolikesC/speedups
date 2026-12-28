# Packed selection under a stronger baseline

**Verdict — a niche optimization.** Screening a temporary column helps
when most rows can be excluded by one ID byte and the payload contains
many occurrences of watched IDs. A native substring search can already
avoid the Python row loop and all explicit input copies in clean buffers.
A sparse result alone does not justify building a column.

## Contract and competing methods

For whole fixed-stride records in a bytearray, return an ordered tuple of
owned copies of every record whose leading ID is in a supplied tuple of
up to eight equal-width, nonempty byte strings. ID width cannot exceed
the stride. Repeated rows survive, duplicate keys have no extra effect
and the input remains stable during the call. No method keeps a cache.

* **Direct** tests the watched tuple in place at each record boundary.
* **Native** searches the entire frame for each distinct key using
  `bytearray.find`. Keep only aligned hits. After any hit, resume at the
  next record start, even if it overlaps the match. No other eligible
  start lies between them. For multiple keys, merge the next aligned
  offset from each stream in ascending order. Equal-width distinct keys
  cannot match the same start. A single key bypasses the merge.
* **Edges** tries the last ID byte on 256 records, then the first if
  needed. A table converts a strided column into flags. Accept at most
  one flagged row per 16, verify full IDs at flagged offsets and retain
  the table for blocks of up to 2,048 rows. A dense block triggers direct
  checking from its first row. Small inputs use direct checks.
* **Interior** adds one pilot only after both edges fail. Look at up to
  eight interior positions from right to left, choosing the first where
  watched keys differ. Otherwise try the penultimate byte if interior.
  This costs up to 8(k − 1) byte comparisons for k keys and one extra
  table and pilot. Every real match must pass the chosen byte test.
  Pilot quality affects work only. Rejected pilots emit nothing.

## Controlled transfers

Run `python3 -B independent.py` with Python 3.10+. Each case uses seeds
37 and 109, one frame of 4,096 distinct source IDs per seed in a permuted
order. Each method returns identical full records. Totals below cover
8,192 rows per case.

* **Pixels** selects one exact RGBA color in a false-color raster. Red
  and alpha are constant. Two matches return eight bytes across both frames.
* **Nodes** selects outgoing graph edges by four watched sources. Each
  record holds two eight-byte IDs. Every destination is a watched node.
* **Pages** uses the same links but encodes 64 KiB page offsets. Both
  extreme bytes and the penultimate byte are constant.
* **Quiet** holds page sources, order and keys fixed and changes only
  destinations to the next page in a cycle.
* **Striped** keeps the cycle but uses four page offsets per 256-page
  band. The watched keys cover every value of the chosen interior byte.
  Each graph case returns eight complete links totaling 128 bytes.

| Case | Native finds | Alignment checks | Edge prefix tests | Interior prefix tests | Interior flag finds | Interior temp bytes written |
|---|---:|---:|---:|---:|---:|---:|
| Pixels | 4 | 2 | 8,192 | 32 | 38 | 19,974 |
| Nodes | 8,206 | 8,200 | 128 | 128 | 134 | 16,904 |
| Pages | 8,206 | 8,200 | 8,192 | 128 | 134 | 19,992 |
| Quiet | 24 | 16 | 8,192 | 128 | 134 | 19,992 |
| Striped | 24 | 16 | 8,192 | 8,192 | 0 | 4,632 |

Direct uses 8,192 tuple prefix tests and zero temporary byte writes per
case. Each test can examine several keys. On pages, the extra pilot
reduces Python prefix tests from 8,192 to 128. Changing only destinations
cuts native finds from 8,206 to 24 with the same projection work. The
striped family defeats the improvement entirely. It adds 1,544 temporary
byte writes over edges and still performs every direct comparison.

## Costs and limits

Each method validates the same keys. Native search feeds eight keys in
total to two deduplication dictionaries per graph case, creates eight
streams, writes 16 head offsets and inspects 60 head entries to merge
them. Its logical search spans total 524,224 bytes per graph case or
32,768 for pixels. A span runs through the hit or failed search boundary.
Native search can skip positions, and successive spans can overlap.
These figures do not count physical reads or native comparisons.

On pages, interior selection makes eight watched-byte comparisons and
builds six 256-byte tables with 24 marks. Ten blocks including rejected
pilots copy 9,216 column bytes and write 9,216 flag bytes. Counting scans
all flags and searching spans 8,192 accepted positions. Peak explicit
scratch is 4,352 bytes. Byte counts exclude object headers, references,
allocator internals and the separately reported output. Fixture generation
and differential checks are outside the selection contract.

The extra probe must save enough full-ID checks to pay for discovery,
gathering, translation and both flag passes. A failed extra pilot costs
at most 768 + k temporary byte writes per frame. Against native search,
the number of keys and unaligned hits matters as well. No timing or
universal speedup follows. This combines familiar column projection and
exact filtering with bounded probing. The competitor uses substring
search and an ordered merge.

The script compares with a separate row-slicing oracle, clears each input
and rechecks saved replies after later calls. It also checks overlaps,
duplicate keys, a dense block after a successful pilot, and 7,168 native
versus direct comparisons over all eight-byte binary-alphabet inputs.
