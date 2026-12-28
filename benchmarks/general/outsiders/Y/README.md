# Reserving space for a columnar catalogue export

This application uses the parts operation from target Y. Each supplier
batch appends the same number of products to every column file. The
allocator reserves whole pages, and a column can switch to a fresh file
after an append. This models spare bytes in an export buffer. Pages can
span many batches, records can cross page boundaries and each file can
begin with a different amount of free space.

## Inputs and outputs

Each job contains the operation, initial files in schema order and a tuple
of batches. Each file has an integer ID and a triple of bytes per product,
initial free bytes and bytes per page. Width and page size are positive.
The initial free space is nonnegative. Each batch gives a nonnegative
product count and an optional replacement of one file at its current
position. A replacement begins with zero products and zero additional
pages after the old file has handled the batch.

Each allocation notice gives the batch index, file ID and a pair of bytes
granted and spare bytes left. Ties follow column order. The final tuple
lists the ID, products appended and additional pages reserved for each
current file. Existing space is excluded from the page count.

For example, a column with three bytes per product, six free bytes and
five-byte pages accepts two products without a grant. A third product
requires five more bytes and leaves two free.

## Workloads

Both jobs have ten fixed fields and four columns per sales region for
six to nine regions. Each column uses 4,096-byte pages. The generator
varies file IDs, region counts, batch sizes and file rotations.

- The ordinary job starts with one spare page per column. Most of its
  144 batches contain 1–96 products, with occasional combined deliveries
  of 128–639 products.
- The adverse job resumes independently rotated files. Initial space is
  the unused tail of the last page after a prior whole number of records.
  Its 72 bulk batches contain 1,024–5,119 products each. Different starting
  capacities can separate otherwise identical columns, and a batch can
  require allocations in most files.

## Specialist and limits

The specialist tracks each file's byte limit relative to the start of the
job. For a file opened after R products, its initial limit is R times its
width plus the available bytes. Integer division by width gives the last
covered product count. When an append exceeds a limit, round the shortfall
up to whole pages and update that file. File rotation replaces the limit
and resets its counters. The calculation uses only records seen so far.

The method needs linear storage in the column count besides the returned
results. It can inspect every column on every batch. The model assumes
fixed widths, no compression, no per-page headers and no backpressure.
Late corrections or shared free space across columns need different rules.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later and
the reviewed target module. The check compares all four implementations
against an independent simulation that adds one page at a time.
