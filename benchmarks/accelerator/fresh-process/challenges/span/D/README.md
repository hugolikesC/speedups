# Checking the last block of a range

A range query can combine complete blocks with a partial tail. Counting a boundary item twice changes the sum. Omitting it can hide the only minimum or maximum. Padding with zeros can corrupt the extrema of a strictly positive or negative range.

These twelve cases include every window on the tiny arrays. Larger cases pair prefixes and suffixes with singletons on both sides of each cut. Tail lengths cluster around powers of two. Full spans recur after smaller windows.

For example, the first 32 items of the 33-item array all equal the smallest signed 32-bit integer. The last item alone supplies the maximum. Omitting it leaves the minimum unchanged.

Run `python3 -IBS -bb check.py` to check the inputs and sample answers.
