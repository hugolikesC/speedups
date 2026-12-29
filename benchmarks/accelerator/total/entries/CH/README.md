# Restore positions once after grouping

Each stage samples larger sequences at both ends and at regular intervals. A repeat triggers an exact count. The method keeps an ordered dictionary if grouping saves at least one eighth of the calls. Tiny batches use direct mapping unless all inputs agree.

When sources repeat enough, only distinct sources enter preparation. If prepared values also repeat, the method looks up their answers while filling the source dictionary in place. One gather restores every position. A confirmed single group needs just one answer and tuple repetition.

Distinct inputs can incur extra memory for all prepared values. Sampling can miss extensive reuse. Start with the integers 0 through 4095 in order. Keep the first and last 64 entries and every multiple of 64. Replace all other entries with zero. These prepared values look unique in the sample, so finish runs at every position.
