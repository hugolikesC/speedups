package main

// Inspect at most 128 slice lengths, spread across the batch. Subtract
// trim per document because a match must fit before its end.
func volumeG(items [][]byte, trim int) int64 {
	n := len(items)
	var sum int64
	if n <= 128 {
		for i := range items {
			sum += int64(max(0, len(items[i])-trim))
		}
		return sum
	}
	// Vary the offset within each stratum so alternating long and short
	// entries both contribute. An odd step visits all 128 offsets.
	for i := 0; i < 128; i++ {
		offset := (79 * i) & 127
		pos := (128*i + offset) * n >> 14
		sum += int64(max(0, len(items[pos])-trim))
	}
	return sum * int64(n) >> 7
}

func chooseG(files, words [][]byte) int {
	n := int64(len(words))
	if n < 32 || len(files) == 0 {
		return 0
	}
	queryBytes := volumeG(words, 0)
	mean := int((queryBytes + n/2) / n)
	starts := volumeG(files, mean-1)
	if n*starts <= 128<<10 {
		return 0
	}

	// Very short terms leave little room to stride or share trie edges.
	if queryBytes <= 2*n {
		return 2
	}

	// Longer words favor selective anchors. For a large vocabulary,
	// discount the trie's scan advantage by its estimated construction
	// cost. The constants are heuristics in units of input bytes.
	cutoff := 192 + 8*int64(mean)
	if n > cutoff && starts*(n-cutoff) >= 8*queryBytes*n {
		return 1
	}
	if queryBytes <= 4*n {
		return 2
	}
	return 0
}
