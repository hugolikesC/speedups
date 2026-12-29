# Cell labels for drawing anchors

A spreadsheet drawing tool stores the anchor point of each shape. Its layout export uses one-based R1C1 addresses as ASCII bytes. The editor shows the same cells as A1 labels. Several shapes can start at different points inside one cell and need the same label.

Each anchor is a 48-bit integer. From the most significant end it contains a zero-based row in 20 bits, a zero-based column in 14 bits and two seven-bit offsets within the cell. Each offset represents a fraction of the cell dimension in steps of 1/128. The tool discards those offsets only when it needs the containing cell.

For example, anchor 425984 is at the start of the first row's 27th column. The export address is `R1C27`. Since the letters start at A and carry from Z to AA, the editor displays `AA1`. Adding any offset from 0 through 16383 leaves that label unchanged.

## Input construction

A seed selects a window of 128 columns by 64 rows and an initial offset. The generator visits the first k cells of that window in row order and cycles through them. The window fits on the sheet, so different positions in one cycle have different addresses. The offset advances by 173 modulo 16384. The odd step visits every offset before repeating, keeping anchors distinct even if they all use one cell.

## First batch

The direct path produces the export address and converts it to a label. Reusing a finished result for an equal address saves parsing the column, converting it to letters and joining it to the row.

When only the displayed labels are needed, the batch implementation can skip the export format. Shifting an anchor right by 14 bits gives an exact cell key. On the first visit to a cell, two more dictionaries supply the column letters and row digits. These parts can recur even when all cell addresses differ. The column limit guarantees at most three letters, so two divisions with remainders suffice. The implementation appends one result per input in order.

The three dictionaries start empty on each call and grow with distinct cells, columns and rows. Widely scattered points can miss all three lookups. For small batches or a diagonal crossing new rows and columns, the extra dictionary work and storage can outweigh reuse.
