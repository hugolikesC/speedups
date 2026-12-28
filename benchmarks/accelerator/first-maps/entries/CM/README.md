# Transit departure board service minutes

A transit board groups departures that display the same hour and minute. The input is a departure time in whole seconds from midnight at the start of the service day. The output is the zero-based service minute for that departure. The board can use these numbers to merge rows and keep night buses after the last evening departure.

The service day can extend past midnight. The departure at 86,399 seconds belongs to minute 1,439. One second later the board starts minute 1,440, keeping the following morning in sequence. Partial minutes round down.

The synthetic schedule covers 30 hours, or 108,000 seconds. A seed selects a starting second and a stride one greater than a multiple of 30. The only prime factors of 108,000 are 2, 3 and 5, so every stride is coprime to the window length. Walking by that stride visits every second before repeating. This gives distinct test inputs even for 8,192 departures. The conversion also works for any nonnegative whole second up to ten to the twelfth power.

The scalar operation divides by 60 with integer floor division. The batch version maps the built-in floor division operator over the input and an iterator repeating 60. The input determines the length. Every position gets exactly one division, including duplicates, with no dependence on schedule order. This avoids a Python function call per departure and needs only the result tuple and constant working space.

For very short batches the cost of creating two iterators may outweigh the saved calls. A batch containing many copies of a few timestamps might favor looking up each distinct result, especially if that also lets repeated positions share large integer objects.
