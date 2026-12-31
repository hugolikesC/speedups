# How different are pages linking to the same destination?

For each ordered pair of links to the same target document, square the difference between their source file sizes. The total is in squared bytes. Large gaps weigh heavily. Popular destinations contribute more pairs, so the total can rise even if typical gaps stay constant.

The two collections may differ. Each occurrence counts separately. With one collection used twice, reversing a pair counts again and pairing a link with itself contributes zero.

The specialist groups the smaller collection by target, storing count n, sum S of source sizes and sum Q of their squares. A matching source of size x contributes n × x² − 2 × S × x + Q. When both bindings share one tuple, each group contributes 2 × (n × Q − S²).
