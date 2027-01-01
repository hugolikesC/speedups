package main

// chooseBY treats frequent two-byte endings as a sign of fewer distinct
// anchors. A common initial byte on those terms also favors sharing trie paths.
func chooseBY(files, words [][]byte) int {
	const crossover = 384
	n := len(words)
	if n < 24 || len(files) == 0 || len(files) == 1 && len(files[0]) == 0 {
		return 0
	}
	if n >= 2*crossover {
		return 1
	}

	// Sample the midpoint of each bin in units of 1/64 of a term.
	var recent [256]uint32
	var single, short, long, shared, sameStart int
	k, step := min(n, 64), max(n, 64)
	for pos := step / 2; pos < n*64; pos += step {
		w := words[pos/64]
		m := len(w)
		if m <= 4 {
			short++
		} else if m >= 16 {
			long++
		}
		if m == 1 {
			single++
			continue
		}

		// Keep the exact pair with an occupancy bit, including for two
		// zero bytes. Slot collisions can evict a pair but cannot fake a hit.
		a, b := w[m-2], w[m-1]
		slot := a*31 + b
		pair := 1<<16 | uint32(a)<<8 | uint32(b)
		last := recent[slot]
		if last>>8 == pair {
			shared++
			if byte(last) == w[0] {
				sameStart++
			}
		}
		recent[slot] = pair<<8 | uint32(w[0])
	}

	// Distinct short pairs can be checked without setting up three strides.
	if single*4 >= k {
		return 1
	}
	if short*2 >= k {
		if n >= crossover/2 || shared*4 >= k {
			return 1
		}
		return 2
	}
	// Longer keys raise the estimated trie setup cost. Reused ends lower
	// the crossover gradually, with more weight for agreement at both ends.
	if n*(k+shared+2*sameStart) >= crossover*(k+long) {
		return 1
	}
	return 0
}

func chosen(files, words [][]byte) []uint64 {
	switch chooseBY(files, words) {
	case 0:
		return scanG(files, words)
	case 1:
		return matchBH(files, words)
	case 2:
		return matchAE(files, words)
	default:
		panic("choice")
	}
}
