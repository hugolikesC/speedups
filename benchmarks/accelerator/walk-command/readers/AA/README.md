# A byte cursor for workflow requests

The reader counts commas before the first closing bracket to size the successor and cost slices. This also gives the index bound before the first conversion. A nonempty list of m queries has exactly 2m minus 1 commas. The cursor independently checks every bracket, separator, integer, field range and the end of input.

Compact single digits consume their delimiter immediately. Longer tick counts use groups of four digits followed by individual digits. The reader accumulates at most 16 digits, so even the largest intermediate fits in a signed 64-bit integer. Extra digits fail the delimiter check. Zero permits a minus sign but no further digits.

The extra scans cost linear time and avoid growing the output slices. Each slice holds at most 200,000 entries. The cursor uses constant auxiliary space and leaves the input untouched. This reader accepts only the specified numeric arrays within 16 MiB.
