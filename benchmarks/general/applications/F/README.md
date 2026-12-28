# Ink coverage in revised CMYK swatch proofs

A print shop checks how many dots each plate will print, how much paper receives any ink and how many positions receive all four inks. A proof arrives as a complete byte string. The print queue opens empty, then receives a 512 by 360 dot sheet of 24 halftone swatches and twelve revised sheets. Each revision adjusts one or two ink settings. The generator supplies no edit locations.

## Reading the report

Each four-byte packet represents eight horizontal positions. Its bytes contain the cyan, magenta, yellow and black masks in that order. Matching bit positions refer to the same spot on paper. For example, the eight bytes `F0 0F 00 00 FF FF FF FF` in hexadecimal deposit 12 cyan, 12 magenta, 8 yellow and 8 black dots. All 16 positions receive ink, and 8 receive all four inks.

The summary is a tuple of six fields.

1. Byte length.
2. First three bytes, or the entire input if shorter.
3. Last three bytes, or the entire input if shorter.
4. Four plate dot counts, including any trailing bytes.
5. Four counts of positions with at least one ink.
6. Four counts of positions with all four inks.

For the last two fields, entry zero is the report for the current packet alignment. Entries one through three count complete packets starting at the corresponding byte offset and continuing every four bytes. These alternate alignments let a fragment begin partway through a packet. Incomplete packets contribute to the individual plate totals only.

## Combining and updating proofs

The scanner separates every fourth byte into an integer. Bitwise union and intersection count marked positions across the four plates. Shifting a plate by eight bits selects its next byte for a different alignment.

Joining summaries rotates the right counts by the left length modulo four. The saved boundary bytes supply every packet crossing the join. Each complete packet belongs to one side or crosses the join exactly once. The result therefore describes the concatenated bytes under either grouping of three fragments.

The online specialist divides a proof into 8 KiB strips. A strip owns all packets starting inside it and includes up to three extra bytes for that calculation. Individual plate counts exclude those extra bytes. The specialist compares each strip and its extra bytes exactly before reusing counts. It replaces changed contributions and rebuilds on a length change. It keeps about one proof in memory and may compare every byte even on an unchanged sheet.

This format assumes one bit per ink per position, with no headers or row padding. Dot counts exclude physical effects such as ink spread.

Run `python3 -B -bb check.py` with Python 3.10 or newer to compare complete reports with an independent byte-level count.
