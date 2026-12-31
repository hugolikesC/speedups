# How long do mobile library returns stay unavailable?

A van collects a sack of books at a stop. The depot publishes all returns in that sack when the last book is scanned. Each sack record gives its ticket, route, book count and minutes remaining until departure from the final stop.

Pair each sack with historical trips on its route. A trip records its identifier, route, drive home in minutes and unloading time in seconds. Try every central desk observation with each pair. These records give a shift identifier, books ahead in the queue, seconds per scan and seconds to open the sack.

The answer sums book-seconds from collection to publication across scenarios. Routes with more observations carry more weight. The synthetic model assumes a common desk pool independent of route, a steady scan rate within each shift and no interruptions or reservations.
