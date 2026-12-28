# Print proofs for a garden exhibition

A public garden is assigning plant-themed art exhibits to display bays. Each
bay has a sign holder with a fixed number of columns and rows, plus directions
for visitors. Each exhibit has a title and an optional caption. Moving an
exhibit changes which directions and sign dimensions the printer should use.

The input contains initial field pairs and a sequence of print queues with
absolute edits. A title selects a bay, the bay selects its dimensions and
directions, and the title prefixed with `note/` selects the caption. These
keys are distinct. All edits take effect before printing, even for an empty
queue. Local plans swap two exhibits at a time. Turnover plans reshuffle the
whole allocation and request a fresh queue. Both include occasional revisions
to signs and captions, plus extra copies for two-sided displays.

The proof uses fixed-width ASCII text. The bay and uppercase title fit on one
line. Directions always fit in the remaining space after word wrapping. The
printer inserts the wrapped caption above the directions only if it fits in
full. It then marks every standalone reference such as `Gate C` for printing
in the gate's color. The space may have become a newline. Each reply gives
the exact proof and all gate letters with zero-based, half-open character
ranges covering the complete references. Copies retain their queue positions.

The direct path lays out each sign and scans it with a compiled expression.
The integrated path watches the assignment, selected bay and caption, then
fits lines and renders the text in two pure stages. A move switches the bay
dependency. A caption edit that still fails to fit can leave the layout
unchanged. Searching the rendered strings lets identical proofs share matches
and ensures omitted captions contribute no highlights.

Short signs can be cheap to recreate. Frequent moves reduce reuse, and keeping
dependencies, hashing text and converting matches to printer instructions
all cost work. Small caches can evict a queue before its next print run.
