package main

// Estimate the mean (rounded up) and minimum from at most 64 slice
// headers. An odd step samples both sides of an alternating sequence.
func lengthsR(items [][]byte) (mean, shortest int) {
	step := ((len(items) + 63) / 64) | 1
	total, count := 0, 0
	shortest = len(items[0])
	for i := 0; i < len(items); i += step {
		n := len(items[i])
		total += n
		shortest = min(shortest, n)
		count++
	}
	return (total + count - 1) / count, shortest
}

func chooseR(files, words [][]byte) int {
	n := len(words)
	if len(files) == 0 || n <= 24 {
		return 0
	}
	mean, shortest := lengthsR(words)
	// Long terms increase trie construction work. A high minimum also
	// lets the strided search skip more positions, up to its stride cap.
	trieAt := 16 * (12 + mean + 3*min(shortest, 5))
	short := shortest <= 3 && mean <= 5
	if n < trieAt && !short {
		return 0
	}

	// Require enough text to spread the cost of building the trie over.
	// A sparse sample can overestimate the collection size, so widen first.
	avgFile, _ := lengthsR(files)
	text := int64(avgFile) * int64(len(files))
	if n >= trieAt && text >= int64(16*n*mean) {
		return 1
	}
	// The pair index avoids multiple alignments for mostly short terms.
	if short && text != 0 {
		return 2
	}
	return 0
}
