# Counting time at each net load

An interval adds its weight at the start and subtracts it at the end. For sparse timelines a pending interval combines consecutive identical ranges by adding their weights. It absorbs a following range of equal weight starting at its end. Cancelled runs need no table writes. The table combines remaining changes by time before sorting just the surviving boundaries. Horizons up to twice the event count use an array instead.

Between consecutive boundaries the load stays constant. The sweep credits each span to that load before applying the next change. A marker at the horizon closes the final span. Sorting the totals reports each occupied level once.

For n events, expected time including sorting is O(n log(n+1)) and space is O(n+1). Dictionary performance depends on hashing. If times or possible loads reach the integer hash modulus, sorting endpoints and spans avoids large collision groups at the cost of extra storage.
