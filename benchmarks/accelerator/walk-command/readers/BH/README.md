# Reading a bounded workflow record

The first closing bracket and the commas before it give the state count. After the costs, each opening bracket denotes a query pair. Counts and minimum remaining lengths bound allocations before the reader creates each output slice. These extra scans cost linear work. The cursor independently checks all punctuation, array lengths, numeric ranges and trailing whitespace.

Four or eight bytes can be read together after checking available space. Each byte must have high nibble three and retain it after adding six. This accepts exactly ASCII digits. Combining neighboring digits produces pairs below 100, groups below 10000 and eight-digit values below 100000000.

Indices and costs consume at most seven digits. Tick counts consume at most sixteen, which fit signed 64 bits. Required delimiters reject excess digits and leading zeroes. A minus can precede zero in every field. The reader handles only this fixed layout and retains no input slices.
