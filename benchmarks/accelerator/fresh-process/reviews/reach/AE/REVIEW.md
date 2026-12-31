# A two-link answer behind a full manual scan

I found no correctness defect in `native/reach/BT/candidate.rs` by inspection. Under `FORMAT.md` limits, vertex IDs fit below the end marker and request numbers fit in 16 bits. Every older stack link lies below the next shifted request number, even after an early return. Marking on discovery prevents repeat pushes. Exhaustion rules out a path. Equal endpoints and empty sources need no allocation.

Each product links first to its guide, then to a topic in a shared manual. Only the guide links to its checklist. The stack expands the manual first. Its n topics each link to the next d topics cyclically, with d equal to the smaller of four and n minus one. Every request therefore scans nd + 3 edges. At n = 4,096 this gives 16,780,288 inspections across 1,024 distinct requests.

Using the same discovery marks with a FIFO queue preserves reachability. It expands the guide first and reads three edges per request, 3,072 overall. Reversing the product links would favor the stack because the queue would then scan a manual page first.

Python checks modeled traversal order. These counts concern BT directly. I did not run Rust or establish the cost of automatic dispatch.
