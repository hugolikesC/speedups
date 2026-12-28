# Canonical room labels

A venue directory imports room labels from two building systems. One sends
labels such as abc/b09/0512 and the other uses underscores. The directory
uses uppercase letters and hyphens, so the first example becomes
ABC-B09-0512. Its last four digits still identify floor 05 and door 12.
Leading zeros matter.

Each input is printable ASCII bytes. The generator subtracts one from
the seed and uses the upper bits for a synthetic three-letter site code.
The low 16 bits choose the starting address. There are 32 buildings,
32 floors per building and 64 doors per floor. An odd stride visits all
65,536 addresses before repeating because
the address count is a power of two. Splitting each address into building,
floor and door preserves its identity. The two export styles vary by
building. The conversion works with either style in any order.

The scalar operation uppercases the label and replaces both separators.
These changes affect disjoint bytes. The batch operation builds one local
translation table and passes it to bytes.translate for each label. This
combines the changes in a single pass over each label. When the endpoints
agree, an exact count checks whether one converted label can fill the
entire reply. Immutable bytes make sharing safe.

The table takes setup work even for a pair of different labels. Matching
endpoints can trigger an extra scan on a mixed batch. If a few distinct
labels recur frequently, caching whole converted labels may save more
work. The function retains no table or answers between calls.
