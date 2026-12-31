# Reading a bounded matrix schedule

The reader checks the byte limit first and stores up to sixteen state entries locally. Their count fixes every matrix dimension. When the remaining bytes cannot fit two matrices, the reader tries one. Otherwise it counts opening brackets to size the output. Each matrix needs one opener plus one per row.

An iterative state machine checks every delimiter, row width and matrix height independently of that estimate. Only four JSON whitespace bytes are skipped. A minus must touch a digit. Zero ends the number immediately, so another digit fails the separator check. Each accepted magnitude is at most 10¹⁵ before another digit is appended, keeping intermediate arithmetic within int64.

Three bounded backing arrays hold numbers, rows and matrices. Capacity limits isolate adjacent slices. Reading takes linear time with an extra bracket scan for longer inputs. The grammar accepts only this integer layout. Failures discard all partial results.
