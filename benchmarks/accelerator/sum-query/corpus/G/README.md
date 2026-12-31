# Size dispersion among sibling documents

How uneven are document sizes within their immediate directories? Pair each row of `pages` with every row of `pages2` in the same directory. Square each byte difference and sum the results. Large gaps and directories with many pairs carry extra weight.

With one table on both sides, each self-pair adds zero. Files of four and seven bytes contribute eighteen squared bytes across the two orders. Repeated rows count separately.

The specialist groups the smaller input by directory, storing count n, total bytes S and sum of squares Q. Each matching size x on the other side contributes n × x² − 2 × S × x + Q. When both names refer to one tuple, each directory contributes 2(n × Q − S²) directly.
