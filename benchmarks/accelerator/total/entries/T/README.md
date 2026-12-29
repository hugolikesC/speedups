# Reusing keys and repeated blocks in two stages

For one or two items, scalar comparisons suffice. Batches of three through eight use two local dictionaries to share both stages.

Larger batches check the raw keys and then the prepared keys. A unique middle key and different endpoints skip grouping. Otherwise the middle key's frequency suggests a block count. The full tuple must equal that many copies of the prefix before the method processes just one copy. Other detected repeats use an insertion-ordered dictionary. Replacing its values keeps the keys in order. Restoring positions in reverse stage order also works for unhashable answers.

Work is expected linear with linear temporary space. Distinct keys still incur scans. Nine keys consisting of four A values, one B and four C values defeat the repeat check at both stages if preparation preserves the groups. A direct map can then avoid the extra work.
