# Stadium walking distance without a seat loop

The specialist reads the dimensions and four walking distances in centimetres from the stadium query. Each successive row adds one seat.

Let S denote sections, R rows per section and F front seats. Row r has F + r seats. The average section index is (S − 1)/2 and the average seat index in that row is (F + r − 1)/2. Twice the mean walk is A + Br. A includes twice the entrance walk, S − 1 section lengths and F − 1 seat widths. B is twice the row pitch plus one seat width.

Summing row widths gives W = R(2F + R − 1)/2 seats per section. Weighting each width by its row index gives M = R(R − 1)(3F + 2R − 1)/6. The total is S(AW + BM)/2. Combining denominators leaves one exact division by twelve. The operation count stays fixed as the integers grow.
