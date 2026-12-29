# Print labels for cut sheet packs

Each ticket routes one pack through a print queue. The first seven capital
letters identify the print run and the next three identify its slot. Two
different slots may need exactly the same product label.

For example, `ABCDEFG-XYZ/ivory_mat_board:300*900@12` becomes the product
specification `ivory_mat_board:300*900@12` in `prepare`. The result of
`finish` is `Ivory Mat Board - 300 x 900 mm - pack of 12`.

The format reserves capital letters, the hyphen and the slash for the
routing prefix. Product names consist of lowercase ASCII words separated
by underscores. A colon introduces two decimal dimensions in millimetres
separated by an asterisk. The number after the at sign gives the pack
size. The input contains no line breaks.

## Batch conversion

`fast` joins the tickets with newlines. One byte translation removes
routing characters and maps underscores to spaces. A newline is a word
boundary, so ASCII title casing and punctuation replacements can run
across an entire batch. One decode and split restores the label strings
in input order.

When complete lines sampled near the ends show repetition, the function
can render each distinct specification once and look up the labels in
the original order. When the sample contains just one product, a further
check compares the whole buffer with itself shifted by one line. The
length including a final newline must also be an exact multiple of that
line width. Together these checks prove that a single label can be
repeated. A different product hidden in the middle fails the check.

Batch processing allocates temporary buffers proportional to the text
size. Grouping adds a dictionary and can cost more than it saves when
few products recur. The sample can also miss repetitions. Tiny jobs may
favor the two direct functions. Allowing capital letters or hyphens in
product names would require a different way to strip the routing prefix.

## Reproduction

`make` writes run and slot numbers in base 26. Three letters distinguish
all 8192 slots. Product groups step through a grid of 128 widths and
128 lengths. The step of 509 is odd and coprime to the grid size of
16384, so groups cannot share a dimension pair within a run. Group
selection uses the slot index modulo the requested number of groups.

Run `python3 -B -bb check.py` with Python 3.10 or newer. The checks cover
the example, an independent parser, ticket and group uniqueness,
permutations, mixed runs, repeated rows and an empty queue.
