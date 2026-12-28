# Print signs for a public garden trail

A garden has 160 display bays and can prepare 16 for a weekend show. Each bay has a proposed exhibit and belongs to one of 24 trails. Its 150 cm shelf holds one sign and a row of 20 cm pots. The planner selects the bays that can display the most pots. A tie goes to the lower bay number. Each draft returns the selected bays in that order, with the exact text to print, panel width in centimetres and number of pots for each bay.

The trail heading breaks at the space that minimizes the longer line, taking the first such space on a tie. A single word stays intact. The exhibit title occupies a separate line. Characters take 2 cm each and the panel needs a 2 cm margin on each side. The printer rounds the required width up to the next multiple of 10 cm, keeping exact fits. For example, an eight-character longest line needs 20 cm, leaving room for six pots.

## Drafts

The setup tuple holds trail headings, exhibit titles in bay order, trail IDs in bay order and the selection count. Each frame contains three tuples of index and replacement pairs for those respective tables. All changes apply before selection. Indices start at zero. Text is printable ASCII with single spaces between words. Every resulting line must fit on a shelf and the selection count must be positive and at most the number of bays.

Both streams open on the same plan. Each of the next 15 local drafts revises one heading, six titles and five trail assignments. Turnover simulates replanning much of the show with 15 heading replacements, 104 title replacements and 104 assignments per draft. A replacement may repeat the current value.

## From print copy to space allocation

The first queries wrap the shared headings. Each bay query reads its current trail ID, asks for that heading and appends its own title. This lets bays share a heading while following a new dependency when they change trails. The returned strings feed a map that measures panels. A second stage converts widths to pot counts, then the ranking returns bay positions. Different signs can use the same panel size. The planner measures the winning signs again to include the dimensions in each print order.

The direct implementation wraps and measures each trail heading once per draft, computes capacities for every bay, sorts stably and assembles only the winning signs. Both paths process the full list of bays. Tracking dependencies, retaining strings and looking up short calculations can cost more than recomputing them, especially when many titles change together.
