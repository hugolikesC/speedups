# Matching rail itinerary labels

A timetable importer compares printed journey legs from several export formats. The key preserves the operator, four-digit service number, ordered station pair, departure and arrival times, and an optional next-day marker. For example, `ar-0148 | oak -> bay | 21:40 -> 00:15+1` becomes `AR0148/OAK>BAY/2140>0015+1`.

The synthetic labels use printable ASCII bytes. Operators have two letters and stations have three. Times use two digits each for hours and minutes. Spaces, dots, colons, hyphens and equals signs are cosmetic in these formats. A greater-than sign always marks direction, and a slash or vertical bar separates sections. The plus sign in `+1` matters for overnight journeys. Free text or codes with significant punctuation would need a different rule.

## Distinct inputs

The seed selects a starting service number, origin, journey length, departure slot and operator. Their respective ranges have 8192, 32, 16, 64 and 4 choices, covering all allowed seeds. Service numbers advance by one and wrap after 8192. Each batch therefore has distinct service numbers even at maximum size. Formatting changes preserve all four digits.

## First batch

The scalar operation uppercases letters, standardizes section separators and removes cosmetic characters. The batch path constructs one byte translation table inside the call and combines these operations in a single translation of joined rows. A zero byte separates records. It cannot occur in the input, survives translation and cannot be produced by any other byte. Splitting there recovers every independent key in order.

Very small batches use the scalar path. A constant batch needs one conversion. Otherwise the first and last 32 labels, or all labels for a shorter batch, guide grouping. If at most half the sample entries are distinct, the function translates each distinct full label once and looks up the result for every original position. The sample never authorizes equality between labels.

Joining and splitting require temporary storage proportional to the bytes processed. Table construction and sampling can dominate short jobs. A repetitive middle can escape detection, and repeated ends can invite unnecessary dictionary work. Both routes still return the same complete tuple.
