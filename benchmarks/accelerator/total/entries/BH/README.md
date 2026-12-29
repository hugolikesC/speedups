# Reusing complete blocks and individual keys

Each call processes blocks of up to 1,024 inputs. Both stages compare
each block with the previous one and can reuse its entire reply.
Otherwise a dictionary of completed answers can cover the block.
For large blocks, itemgetter retrieves those answers in order with one
lookup per key. A miss discards only lookups. No callback has run yet
for that stage of the block.

Rotating samples guide whether to compute missing keys once or map
directly. Distinct raw keys can still share prepared results. Both
dictionaries start empty and total storage is linear.

Changing keys can waste lookups. In one 1,024-item block, put unique
positive integers in the first four positions of every group of 32
and zero elsewhere. With identity preparation, both samples see only
distinct values and miss all the repeated zeros.
