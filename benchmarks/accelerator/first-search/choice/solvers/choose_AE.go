package main

// chooseAE estimates how often two sampled term bytes agree. A small
// effective alphabet makes shared anchors more likely, favouring a trie.
func chooseAE(files, words [][]byte) int {
	const samples = 32
	n := len(words)
	if len(files) == 0 || n <= samples {
		return 0
	}

	var freq [256]uint16
	seen, equal, short, long := 0, 0, 0, 0
	for i := 0; i < samples; i++ {
		// One term per stratum. An odd step rotates the relative position
		// to avoid always sampling the same part of a repeating list.
		lo, hi := i*n/samples, (i+1)*n/samples
		offset := (11 * i) % samples
		w := words[lo+offset*(hi-lo)/samples]
		if len(w) <= 4 {
			short++
		} else if len(w) > 32 {
			long++
		}
		// Alternate between prefixes, interiors and suffixes.
		if len(w) > 8 {
			start := (i % 3) * (len(w) - 8) / 2
			w = w[start : start+8]
		}
		seen += len(w)
		for _, c := range w {
			equal += int(freq[c])
			freq[c]++
		}
	}

	// Reciprocal of the fraction of equal unordered byte pairs, rounded
	// to the nearest integer and capped at 256. Squaring assumes adjacent
	// bytes are independent, so this is only a guide to anchor collisions.
	alphabet := min(256, (seen*(seen-1)+equal)/max(1, 2*equal))
	// Prefer the trie near one term per effective pair. Short terms have
	// few anchor choices, while long terms cost more to put in the trie.
	if n >= 2*samples && n*(samples+short) >= alphabet*alphabet*(samples+long) {
		return 1
	}
	// A substantial share of short terms limits useful strides. The
	// pair index needs only one alignment per term.
	if short >= samples/4 {
		return 2
	}
	return 0
}
