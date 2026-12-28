# Garden exhibit stands and printed signs

A public garden revises the installation lists for a plant exhibit. The crew needs to know how many stands will fit along each section of the visitor route and how many sheets of signs to print. Each frame is a fresh plan. Stands held back in one frame do not carry into the next.

## Input and allocation

The payload pairs a tuple of available lengths in centimetres with successive frames. Each frame contains one byte document per section, in route order. A booking occupies a complete line such as

```text
EXHIBIT BLUE GARDEN WALK | qty=3 pitch=60cm
```

Captions start with an uppercase ASCII letter and contain up to 40 uppercase letters, spaces or hyphens in total. Quantity has one or two digits. Pitch is the width per stand including spacing, from 10 to 999 cm with no leading zero. The parser accepts LF, CRLF and a final line without a newline. It ignores other lines. Lengths are nonnegative and all graph arithmetic must fit signed 64-bit integers.

Process bookings in document order. Place as many requested stands as fit, subtract their occupied length and offer the remainder to the next booking. A narrower stand can fit even when an earlier request was only partly filled. For example, three 60 cm stands leave 20 cm of a 200 cm section, enough for one 20 cm stand.

Each placed stand needs one sign. Captions of at most 16 bytes use compact cards, eight per sheet. Longer captions use wide cards, four per sheet. Pool each format across the garden before rounding up. A frame returns `(sections, compact_sheets, wide_sheets)`. Each section is `(rows, free_cm)` with one `(caption_bytes, placed, held)` per booking, including duplicates.

## How the two operations interact

The direct version uses a compiled byte pattern and calculates a fresh plan. The integrated version sends all documents through `search`. Captures supply caption, quantity and pitch inputs to one `graph`. Each placement determines both the next available length and the sign demand. A caption edit alone can move signs between sheet formats. An unchanged space remainder can stop an update from propagating down the section.

The local stream revises one booking at a time, allowing identical documents and unaffected calculations to be reused. Turnover replaces the entire slate. Search still materializes matches on misses, the application compares rows to discover edits, and every reply needs grouping. Changing the number of bookings in any section requires a new graph here. Setup and bookkeeping can outweigh the simple arithmetic.
