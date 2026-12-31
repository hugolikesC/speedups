# Reading a workflow from three numeric arrays

The reader counts commas in the successor array and opening brackets in the query list. Tiny arrays can skip a count when another entry cannot fit. Minimum encoded lengths and the 200,000 entry limits bound allocations before each result slice is created. A separate scan checks every value and separator, including whitespace and the final closing bracket. A malformed message can still incur allocation costs.

State indices use at most six digits and signed costs use seven magnitude digits. With sixteen bytes available, the tick reader checks groups of eight bytes for decimal digits and combines them using integer arithmetic. Short tails use a scalar loop. Sixteen decimal digits fit in a signed 64-bit integer. Required delimiters reject extra digits, including digits following zero or negative zero.

The reader leaves the input unchanged. It requires the complete message in memory, accepts at most 16 MiB and handles only this fixed JSON shape.
