# When does a negative self-loop start charging?

Every step pays the cost of the state it leaves. Starting at a negative fixed point therefore incurs a debit immediately. Reaching that point on the last step incurs no further debit. One case checks both sides of this boundary after 5,000 transitions, then checks the exact step where accumulated credits run out.

The eight cases include interleaved merging paths, opposite lap signs and a zero-cost cycle whose first debit matches a fixed point. Repeated requests test answer order. Large counts reach both signed 64-bit endpoints and exceed them. One isolated request needs just one multiplication despite the unrelated ring of 5,999 states.

The expected answers use exact arithmetic, including telescoping square differences. The checker independently traces each requested orbit to its first repetition, counts full turns and compares ordered answers. Short walks also receive a literal check.
