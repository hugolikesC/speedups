# Mounting exhibit labels from a museum catalogue

Staff at a print museum preview a vertical strip of labels beside each gallery display. They need the top edge of each label and the space left at the bottom. A missing draft can move every later label on the same strip.

The setup lists each board's name, printable width in characters, usable height in millimetres and number of exhibits. Every frame is a complete tuple of byte records in board order, then mounting order. The number of slots stays fixed. The local stream revises one to three records per round. The turnover stream replaces at least half the exhibits, rounded down.

## From record to layout

Each record can contain one public label. Its two consecutive lines begin with `Label title: ` and `Label text: `, each followed by nonempty copy. LF and CRLF are accepted. Other catalogue fields stay off the label. A record without a complete block gets a missing position and takes no space.

The display uses a monospaced grid. Words use printable ASCII, are separated by one space and fit individually on a line. The heading and body wrap separately, fitting as many words as possible on each line. Each card occupies 6 mm of padding plus 7 mm per heading line and 5 mm per body line.

The reply for each board is its name, a tuple of top offsets in millimetres or `None` for missing labels, and signed remaining height. Positions start at zero and continue beyond the board if necessary. For example, two 23 mm cards on a 40 mm strip start at 0 and 23 and leave −6 mm. Staff can see the full overrun before mounting.

## Reuse and costs

The direct version searches once per record and accumulates heights in a single pass. The integrated version searches the batch of bytes and builds a graph from the first set of captures. Each later batch replaces the title and body inputs for changed matches together. The graph converts text to line counts, line counts to card heights and those heights to successive offsets. Each board starts its own sum.

Exact document repeats can reuse search results. Revised wording can keep the same line count, allowing the graph to stop before updating later positions. A changed height near the top can affect the whole strip. Both paths read complete snapshots and return every position. Compilation, storing match details, comparing rows and assembling results can dominate on short records or frequent replacements.
