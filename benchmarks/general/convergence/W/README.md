# Final page fill in a product catalogue

A layout tool needs to know how much body space is occupied before it
appends another block to a catalogue volume. Every page has 48 body lines
after allowing for headers and footers. The input has already been measured.
A listing, a heading kept with its first listing, or a captioned drawing
must fit on one page. Blocks include their own spacing.

The initial state is the number of occupied lines, from 0 to 48. Event
code e denotes a block of height e + 1, from 1 to 36 lines. Place it on
the current page if it fits, including an exact fit. Otherwise start a
new page with that block. Every event gives distinct outcomes from
starting fills 0 and 1. There is no forced page break code.

For example, starting at 38, heights 10, 7 and 4 give fills 48, 7 and 11.
The answer is 11. An empty history returns its initial fill. The requested
output contains one final fill per volume in input order. It omits page
counts, earlier break positions and coordinates.

## Input model

Each seed generates 12 independent volumes with 168 to 215 product
families each. Within a family the base listing height is 1 to 4 lines.
The heading adds three lines to the first listing. Each of the next 18
to 34 listings has a one-in-five chance of wrapping by one or two lines.
Each family has a one-in-three chance of ending with a drawing that
occupies 12 to 36 lines. Repeated heights model a shared layout template.

## Specialist

Work backward over a suffix. Let F(x) be the final fill if the suffix
starts at fill x. Bit x marks a cut wherever F(x) differs from F(x+1).
All 48 cuts are present for the empty suffix.

Prepending a block of height h replaces the sequence of values by F(h)
through F(48), followed by h copies of F(h). Shift the cuts right by h.
If none survive, all possible states after that block give the same
answer. Start at h and replay just the later events.

Otherwise a cut at position 48−h is needed exactly when the shift discarded
a cut. To see why, the first block processed backward gives consecutive
fills h through 48 followed by copies of h. Only the first and last runs
can repeat a value. Removing a prefix and repeating the new first value
at the end preserves this property. For a nonempty suffix the two end
values agree. If a cut survives, F(h) cannot be in the last run, so it
differs from F(48) exactly when it has left the first run. For the empty
suffix the new cut is always needed.

Each call builds the shift and cut masks from the supplied table.
The search examines at most one eighth of each history, then falls back
to ordinary forward replay if still undecided. Long runs of one-line
listings can preserve the initial page position indefinitely. The search
then adds work. Worst-case work is linear in the history length. A
successful search copies the suffix for replay. The method depends on
these packing rules and cannot recover prior pages from a final fill.

Run `python3 -B check.py` from this directory on Python 3.10 or later.
