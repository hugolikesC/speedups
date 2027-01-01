package main

// chooseV favors the trie when many terms start alike and those bytes
// actually occur in the text. Longer terms raise the cost of building it.
func chooseV(files, words [][]byte) int {
	n := len(words)
	if n <= 64 || len(files) == 0 {
		return 0
	}

	// Pick one term per band. Rotate the offset so regular lists don't
	// always contribute the same position in each group.
	var starts [256]uint8
	pairs, short, width := 0, 0, 0
	for i := 0; i < 64; i++ {
		offset := (i * 37 % 64) * (n / 64) / 64
		w := words[i*n/64+offset]
		b := w[0]
		pairs += int(starts[b]) // one pair with each earlier equal initial
		starts[b]++
		width += min(len(w), 32)
		if len(w) <= 4 {
			short++
		}
	}

	// Scale the term count by 1 + min(pairs, overlap, 192)/64.
	// Test the upper bound first so small or varied sets skip text reads.
	// Each matching term initial contributes one unit of overlap per
	// sampled text byte. With no overlap, avoid the trie altogether.
	cutoff := 8*64 + width
	if n*(64+min(pairs, 3*64)) >= 64*cutoff {
		overlap := 0
		for i := 0; i < 8; i++ {
			offset := (i * 5 % 8) * (len(files) / 8) / 8
			f := files[i*len(files)/8+offset]
			k := min(8, len(f))
			at := i * (len(f) - k) / 7
			for _, b := range f[at : at+k] {
				overlap += int(starts[b])
			}
			if overlap > 0 && n*(64+overlap) >= 64*cutoff {
				return 1
			}
		}
	}

	// Short terms limit the stride. A single pair index avoids building
	// anchors for multiple alignments.
	if short >= 32 {
		return 2
	}
	return 0
}
