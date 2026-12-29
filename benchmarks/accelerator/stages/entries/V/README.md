# Locating marked pixels on a tiled drawing

A drawing viewer lists the section containing each marked pixel. The canvas is 65,536 pixels square, divided into 256 by 256 sections of 256 pixels per side. Coordinates start at zero in the upper left. The section list uses lettered columns, numbered rows and inclusive pixel bounds.

The viewer stores a pixel as a 32-bit Morton address. Reading from the most significant bit, each pair of bits chooses left or right, then top or bottom, within the current rectangle. Zero chooses left or top. Eight pairs locate a section. The other eight pairs locate the pixel within it.

The index uses the first 16 decisions as a text key, preserving leading zeros so a prefix selects a larger region. For example, address `0x028C1234` has key `0000001010001100`. Taking alternate characters gives `00011010` and `00000010`, or column 26 and row 2 when counted from zero. The displayed label is `Column AA (x 6656-6911), row 3 (y 512-767)`.

## Reusing the work

The direct path builds the index key and formats both coordinates. Marks in the same section have the same key, so a shared second stage can format their label once. The handwritten batch path skips the text conversion when only display labels are needed. The high 16 bits identify exactly the same section as the text key.

Two more dictionaries share work across distinct sections. Alternating bit masks isolate the column and row. Each masked pattern identifies one coordinate uniquely, so the code can look up that part of the label before decoding the coordinate. On a miss it gathers the separated bits into pairs, then groups of four, then a byte. It formats each column and row at most once per call, with at most 256 entries apiece.

The full label table grows with the number of sections visited. All tables start empty and last for one batch. Short lists or widely scattered marks can leave little reuse to offset the dictionary work. The numeric shortcut depends on this exact address layout and the independent formatting of the two axes.

## Synthetic marks and checks

An odd step modulo 65,536 assigns a distinct section to each requested residue. Another odd step assigns a different within-section address to each position. Both cycles exceed the maximum batch size. The seed sets their starting points. The batch implementation uses only the supplied addresses.

The checks build addresses independently from every column and row pair and compare the displayed bounds. They also cover repeated sections, reordered marks, mixed seeds, empty input and batches ending partway through a cycle.
