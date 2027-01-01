package main

func chooseBJ(files, words [][]byte) int {
	n := len(words)
	if n < 32 || len(files) == 0 {
		return 0
	}

	// Inspect only lengths. Short adjacent runs spread across the list
	// sample both sorted and alternating terms without reading their data.
	short, longer, wordBytes := 0, 0, 0
	for band := 0; band < 8; band++ {
		lo, hi := band*n/8, (band+1)*n/8
		lo += max(0, hi-lo-8) / 2
		for _, word := range words[lo:min(lo+8, hi)] {
			wordBytes += len(word)
			if len(word) < 5 {
				short++
			} else {
				longer++
			}
		}
	}

	// Short terms have few anchors and can reduce the stride. Weight
	// them twice in the trie decision. Raise the crossover for long
	// average paths, since extra nodes cost work on this first call.
	sample := short + longer
	pressure := n * (2*short + longer)
	crossover := 400*sample + 12*max(0, wordBytes-16*sample)
	if pressure < crossover && short <= longer {
		return 0
	}

	// Sample groups of neighbors here too, so alternating empty and
	// nonempty files contribute together. At most 16 lengths are needed.
	seen, size := 0, 0
	for band := 0; band < 4; band++ {
		lo, hi := band*len(files)/4, (band+1)*len(files)/4
		lo += max(0, hi-lo-4) / 2
		for _, file := range files[lo:min(lo+4, hi)] {
			size += len(file)
			seen++
		}
	}
	// Keep the estimated text size scaled by seen to avoid rounding.
	text := int64(size) * int64(len(files))
	if text*int64(n) < (256<<10)*int64(seen) {
		return 0
	}
	// As a setup heuristic, require eight document bytes per term byte
	// before building a trie, even when the term count favors one.
	if pressure >= crossover && text*int64(sample) >= 8*int64(n)*int64(wordBytes)*int64(seen) {
		return 1
	}
	// Below the trie threshold a short majority favors a single pair index.
	if short > longer {
		return 2
	}
	return 0
}
