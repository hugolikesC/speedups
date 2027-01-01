package main

func sampleBQ(items [][]byte, i, limit int) []byte {
	if len(items) > limit {
		i = i * (len(items) - 1) / (limit - 1)
	}
	return items[i]
}

func chooseBQ(files, words [][]byte) int {
	n, m := len(files), len(words)
	if n == 0 || m < 16 {
		return 0
	}

	// Matched terms stay retired only until the file changes. Estimate how
	// many bytes lie beyond an initial scan in each file, weighting large
	// files by their size. Allow more startup work for a larger term list.
	start := max(4096, 8*m)
	size, initial := 0, 0
	const fileLimit, termLimit = 32, 64
	nf := min(n, fileLimit)
	for i := 0; i < nf; i++ {
		length := len(sampleBQ(files, i, fileLimit))
		size += length
		initial += min(start, length)
	}
	if int64(size)*int64(n) < 4096*int64(nf) {
		return 0
	}

	// Repeated two-byte prefixes favor the trie. An eight-bit hash is
	// sufficient here because collisions can only affect the method choice.
	var seen [256]bool
	single, short, long, shared := 0, 0, 0, 0
	nw := min(m, termLimit)
	for i := 0; i < nw; i++ {
		word := sampleBQ(words, i, termLimit)
		switch {
		case len(word) == 1:
			single++
			continue
		case len(word) <= 4:
			short++
		case len(word) >= 16:
			long++
		}
		key := 31*word[0] ^ word[1]
		if seen[key] {
			shared++
		}
		seen[key] = true
	}

	switch {
	case 4*single >= nw || 2*shared >= nw:
		return 1
	case 3*short >= nw && size >= 2*initial, 2*short >= nw && m < 128:
		return 2
	case 2*short >= nw || (m >= 384 && 2*long < nw):
		return 1
	default:
		return 0
	}
}
