# One output tuple across changing blocks

Image codes such as `ink-101` and `ink-103` share the label `INK`. Two
dictionaries track answers by code and by category within a call.

For each block of up to 2,048 items, a sample from both ends and the
interior can skip indexing. When repetition looks plausible, an exact
count must show that at least a quarter of positions can reuse work.
Uniform blocks need one answer. Maps and repeat iterators feed a single
output tuple, so a change of strategy never requires rebuilding a prefix.

Each stage assumes one exact primitive key type and a pure, total callback.
Tables can grow linearly. A counterexample assigns distinct categories to
the first and last 32 images in a full block and every 64th image starting
at index 32. All remaining images share one category. Sampling misses that
repetition and every label gets formatted.
