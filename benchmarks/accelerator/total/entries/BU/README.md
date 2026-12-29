# Reusing final answers across blocks

Each block of up to 2048 records contributes a short prefix and evenly
spaced samples whose positions shift across blocks. If raw repeats look
common, the mapper counts distinct uncached inputs. It groups them only
when that count is at most half the remaining block length.

Preparation can reveal repetition among distinct inputs. For example,
many order quantities yield the same number of complete dozen-packs.
Repeated prepared keys in the sample trigger a dictionary of final
answers. The mapper also keeps the latest directly evaluated group.
If a later sample shares a prepared key with that group, the mapper
indexes the earlier answers. Only exact key matches permit reuse.

Sampling and temporary tuples cost work on cheap distinct records.
Within one block, unique exceptions at every sampled position can hide
an expensive conversion repeated throughout the rest of the block.
