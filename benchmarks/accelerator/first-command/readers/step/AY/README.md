# Reading bounded integer schedules

The reader checks the 128 KiB limit before scanning the input. It reads the state into a fixed buffer of 16 integers. For dimension d, each matrix contributes d + 1 opening brackets after the schedule begins. Counting these brackets sizes the result. The parser still checks every separator, row width, matrix height and trailing byte.

The integer loop consumes digits directly from the original bytes. It applies the sign after checking each magnitude, so negative zero works. A leading zero must end the number. Each multiplication starts at or below the largest permitted magnitude of 10¹⁵ and fits in a signed 64-bit integer.

A single matrix of dimension one or two shares one allocation with its state and slice headers. Larger jobs use three backing arrays with capped slices. The extra bracket scan keeps storage bounded by the shape limits. Only the specified JSON subset is supported.
