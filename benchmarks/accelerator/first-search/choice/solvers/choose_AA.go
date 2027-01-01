package main

// Move the sample within each block so alternating entries get represented.
func pickAA(i, n, blocks int) int {
	return i*n/blocks + ((37*i+17)%64)*(n/blocks)/64
}

// Repeated two-byte prefixes reduce the number of initial trie branches.
// Count them in a bounded sample and lower the trie threshold by at most
// a factor of four. Long terms still need storage for their remaining bytes.
func chooseAA(files, words [][]byte) int {
	n := len(words)
	if n <= 24 || len(files) == 0 {
		return 0
	}

	// Estimate the amount of direct search work from file lengths alone.
	f := min(8, len(files))
	var volume int64
	for i := 0; i < f; i++ {
		volume += int64(len(files[pickAA(i, len(files), f)]))
	}
	if volume*int64(len(files))*int64(n) <= int64(f)<<18 {
		return 0
	}

	// Zero denotes an unused slot. Compare complete pairs on collisions.
	// The byte index wraps, and at most 64 of 256 slots can be occupied.
	var tags [256]uint32
	m := min(64, n)
	repeats, short, width := 0, 0, 0
	for i := 0; i < m; i++ {
		w := words[pickAA(i, n, m)]
		width += len(w)
		if len(w) <= 4 {
			short++
		}
		if len(w) == 1 {
			continue
		}
		key := 1 + (uint32(w[0]) << 8) + uint32(w[1])
		slot := 31*w[0] + w[1]
		for tags[slot] != 0 && tags[slot] != key {
			slot++
		}
		if tags[slot] == key {
			repeats++
		}
		tags[slot] = key
	}

	// Short terms leave few choices of anchor at each alignment.
	// For moderate groups of them prefer one adjacent-pair index.
	threshold := max(384, 16*width/m)
	if 2*short >= m {
		threshold /= 2
	}
	if 4*n >= threshold && n*m >= threshold*(m-repeats) {
		return 1
	}
	if 2*short >= m {
		return 2
	}
	return 0
}
