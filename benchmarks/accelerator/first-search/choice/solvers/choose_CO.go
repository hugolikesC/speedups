package main

// Short literals limit the stride, and matching prefixes share trie nodes.
// Raise the trie threshold for long, unrelated words without sampling any
// document bytes. The weights are heuristics and never affect match results.
func chooseCO(files, words [][]byte) int {
	const samples, base, limit = 64, 128, 64
	n := len(words)
	if len(files) == 0 || n < base {
		return 0
	}
	// Even the largest possible length adjustment cannot change this vote.
	if n >= base+samples*limit/2 {
		return 1
	}

	var previous [64]uint32
	weight := 0
	for i := 0; i < samples; i++ {
		// Move the sample within each equal interval to vary the position
		// selected in periodic lists of terms.
		offset := (37*i + 19) % samples
		w := words[(i*samples+offset)*n/(samples*samples)]
		if len(w) <= 3 {
			continue
		}

		// Remember one exact three-byte prefix per slot. Adding one keeps
		// a prefix of three zero bytes distinct from an unused slot.
		prefix := 1 + (uint32(w[0]) | uint32(w[1])<<8 | uint32(w[2])<<16)
		slot := (prefix * 0x9e3779b1) >> 26
		cost := min(len(w), limit)
		if previous[slot] == prefix {
			cost /= 2
		}
		previous[slot] = prefix
		weight += cost
	}
	// Each extra byte of mean weighted length adds 32 terms to the cutoff.
	if n >= base+weight/2 {
		return 1
	}
	return 0
}
