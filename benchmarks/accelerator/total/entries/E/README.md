# Sampled dictionaries for two mapping stages

Supply pure, total functions. Each stage takes one exact key type from integers, strings and bytes. Constant input needs one evaluation and tuple repetition. Other batches below 16 items use nested maps.

For each larger stage, sample a prefix and regularly spaced positions. Fewer than two sample repeats skip grouping. Moderate repetition prompts a full key scan. With many repeats, try the sample dictionary alone. If a lookup fails, evaluate only missing keys and retry. Answers can be false or unhashable.

Small recurring sets can save work in both functions. Distinct inputs still incur sampling and intermediate storage. Consider 256 unique inputs. Assign distinct intermediate values to indices 0 through 15 and subsequent multiples of 16. Give all 225 remaining indices one shared value. Sampling misses every repeat, causing 256 finishes for 32 distinct keys.
