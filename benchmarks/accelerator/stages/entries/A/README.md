# Resume file copies at complete block boundaries

A file copier writes in blocks of one mebibyte (1,048,576 bytes). After
an interruption it assumes that all complete blocks are valid and rewrites
any partial block. Each input is the length in bytes of a partial copy.
The result is the zero-based byte offset where copying should resume.

For a length of 5,500,000 bytes, `prepare` counts five complete blocks.
That count can also feed a progress display. Multiplying by the block
size in `finish` gives a resume offset of 5,242,880. The copier will
rewrite the remaining 257,120 bytes. An exact block boundary stays put.

Different lengths in the same block have the same count and resume
offset. A table keyed by the count could share the conversion across
all those lengths. Here the conversion is a single shift, so maintaining
the table can cost more work than recomputing it.

`fast` combines both shifts into one bitwise AND. The right shift drops
the lowest 20 bits and the left shift fills them with zeros. Every allowed
length is a plain integer from zero through 10¹⁵ and fits in 50 bits, so
a mask with bits 20 through 49 set gives exactly the same offset. A
built-in map applies this mask in input order using constant auxiliary
state apart from the result. Iterator setup can outweigh the saving on
tiny batches. The mask needs revision for a wider input range, and this
rule requires a power-of-two block size.

The synthetic inputs cycle through `k` consecutive block counts starting
at the seed modulo 8,192. Each partial tail starts at the seed divided
by 8,192 rounded down and grows by 100 bytes per position. Even the
largest tail is only 950,172 bytes, so it cannot change the block count.
Distinct tails make every input length unique within a batch.

Run `python3 -B -bb check.py` to check the generator, boundary cases,
permutations, mixed batches and repeated inputs.
