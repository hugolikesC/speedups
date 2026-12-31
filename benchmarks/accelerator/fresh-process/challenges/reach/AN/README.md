# Reversing reachability batches

Grouping requests by destination requires following incoming edges. In the chain from 0 through 1 to 2, sources 0 and 1 can reach 1. Source 2 cannot. A forward search from 1 swaps the answers for 0 and 2. Replaying those requests in a different order checks whether each duplicate gets its own answer in the right position.

Each of six graphs comes with its transpose. The paired batch swaps endpoints and reverses request order, so its answers must appear in reverse. Cases include parallel edges, isolated vertices, a one-way bridge, 65 destinations, a relabeled path with 208 distinct requests and separate chains of cycles. The checker verifies edge multiplicity and searches individual pairs independently.
