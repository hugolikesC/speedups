# Bookable half hours at park tennis courts

A parks booking system receives a morning window and an afternoon window for each court day. A booking must start on the hour or half hour and fit entirely inside one window. The result is an integer with one bit per available session. Bit zero represents midnight, and bit 20 represents 10:00.

For example, `09:45-10:30,14:15-15:00` offers just two starts, 10:00 and 14:30. Bits 20 and 29 give the mask 537919488.

## Input and conversion

Each record is 23 printable ASCII bytes in the format above. All times fall on quarter hours within one day. Opening ranges from 06:00 to 09:45, the break starts between 10:30 and 12:15, play resumes between 12:30 and 14:15 and the court closes between 15:00 and 18:45. The windows are disjoint.

There are 16, 8, 8 and 16 choices for these endpoints. The generator uses an odd stride modulo 16384, so it visits every combination before repeating. The seed changes the starting point and stride. Every field contributes to the schedule.

For each window, the ordinary conversion rounds the opening up and closing down to half-hour boundaries. Subtracting the power of two at the first slot from the power of two at the stop boundary sets precisely the intervening bits. A bitwise OR joins the two windows.

## Batch strategy and limits

Fixed columns allow direct slicing. The tens digit distinguishes all four permitted minute values, so the batch code obtains both rounding offsets without parsing minute strings. This shortcut requires quarter-hour inputs.

Even distinct court days share windows. At 16 records or more, a fresh cache holds masks for the windows actually seen, at most 128 morning and 128 afternoon entries. Smaller batches skip this setup. Uniform batches need just one ordinary conversion.

If either the first or middle record repeats, the batch computes each distinct day once and looks up its mask in input order. This adds space proportional to the distinct days. A rare repeat can trigger an unnecessary dictionary, and both probes can miss a frequent day. Neither outcome affects the answer. The threshold and probes are heuristics. Short batches with little window sharing may pay more for cache setup, slicing and lookups than for direct conversion.
