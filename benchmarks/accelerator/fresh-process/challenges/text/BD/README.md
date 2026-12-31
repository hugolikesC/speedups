# Overlapping matches across word counts

These cases test whether a batch search tracks every distinct word and counts every overlapping start. Three batches share the same 4,096 bytes and 193 windows. They request 63, 64 and 65 distinct words. Each word has 63 leading bytes of value 255. The first word is absent. The 65th occupies the final block and disappears if the window excludes its last byte.

A run of 4,096 zero bytes contains 4,033 overlapping copies of 64 zeros. Another pair reverses the text, words and windows together. Three markers follow enough zeros for a match and two fall one byte short. Periodic inputs exercise both starting phases and every word length from one through 64.
