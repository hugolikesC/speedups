# Library tote transfers in seven legs

Every collection run ends at a shuttle dock within seven legs. A district has at most 80 scheduled stops plus seven absorbed from a small remainder. Its shuttle therefore has at most 65 stops under the generator's size rule. These bounds are specific to this application.

For a long request from a new stop, the specialist advances seven legs. The resulting stop must lie on a shuttle. One traversal indexes that shuttle in travel order, recording the cumulative charge before each departure. Dividing the remaining distance in legs plus the starting position by the lap length gives the lap count and destination. A prefix difference accounts for partial travel. Two offsets incorporate the seven initial legs and their signed charges.

Short requests run directly. Sparse batches use a dictionary and dense batches use an array. Each shuttle is indexed at most once per call. Time and storage are linear in stops plus requests.
