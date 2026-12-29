# Category labels for a home goods image catalog

An image browser shows the department and collection beside each product
photo. The first directory in every catalog path is a four-digit decimal
category ID. Its first digit identifies one of ten departments. The last
three digits identify a collection within that department. The filename
identifies the photo and has no effect on the label.

For example, both `4008/linen.jpg` and `4008/linen-detail.jpg` have the
numeric category ID 4008. The browser displays `Textiles / 008` for each.
The two-stage implementation reads the ID as an integer, then uses the
quotient and remainder on division by 1,000 to select the department and
format the collection. Sharing the second step across photos in a collection
can avoid formatting the same label repeatedly.

The handwritten batch implementation uses the original directory spelling.
It builds ten display prefixes for the call, picks one by the first digit
and appends the next three characters. Those characters already include
all required leading zeroes. Every input position produces its own result,
regardless of order or repetitions.

Preparing ten prefixes can outweigh the work on a short list. Joining
strings for every photo also duplicates work when many photos have the
same category. The shortcut depends on exactly four ASCII digits at the
start of the path. An export with variable-width IDs would need parsing.

The synthetic catalog gives each photo a distinct image number. Category
IDs advance by 3,001 modulo 10,000 for successive residues of the photo
position modulo k. The stride is coprime to 10,000, so the first k IDs
are distinct for every supported k. The empty case uses no arithmetic
on k.
