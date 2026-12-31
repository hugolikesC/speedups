# Reading bounded workflow integers

The reader scans the original bytes without copying or changing them. Commas before the first closing bracket determine the state count. Opening brackets in the query section determine the pair count. Each count must fit the item limit and leave enough bytes for the declared fields before allocation. These extra scans allow exact slice sizes. Malformed input can still cause bounded allocations before rejection.

Each field consumes its required separator or closing bracket. Zero ends the digit sequence immediately, including after a minus. Other magnitudes use at most 16 digits, enough for the largest tick count. Even sixteen nines fit in a signed 64-bit integer. An extra digit fails the delimiter check. Range checks precede conversion to machine indices.

The fixed grammar accepts only four JSON whitespace characters and requires complete consumption. Reading takes linear time. Tests include 640 generated workflows, malformed tokens, truncations and size boundaries.
