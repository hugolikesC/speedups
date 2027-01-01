package main

// Shared prefixes shrink the trie. Short terms limit the stride and favour pairs.
func chooseBD(files, words [][]byte) int {
	n := len(words)
	if n < 32 || len(files) == 0 {
		return 0
	}
	var volume int64
	for i := 0; i < 8; i++ {
		volume += int64(len(files[(2*i+1)*len(files)/16]))
	}
	volume = volume * int64(len(files)) / 8
	if volume*int64(n) <= 256<<10 {
		return 0
	}

	var counts [256]byte
	var last [256]uint32
	size, short, collisions, shared := 0, 0, 0, 0
	for i := 0; i < 32; i++ {
		// Vary the offset in each block to sample periodic lists.
		offset := (i * 13 % 32) * (n / 32) / 32
		w := words[i*n/32+offset]
		size += len(w)
		if len(w) <= 3 {
			short++
		}
		c := w[0]
		collisions += int(counts[c])
		counts[c]++
		// The leading one distinguishes absent bytes from literal zeros.
		tag := uint32(1)
		for _, b := range w[1:min(3, len(w))] {
			tag = tag<<8 | uint32(b)
		}
		if last[c] == tag {
			shared++
		}
		last[c] = tag
	}

	limit := 420
	if collisions >= 62 { // At least one eighth of the 496 pairs share an initial.
		limit = limit * 2 / 3
	}
	if shared >= 8 {
		limit = limit * 2 / 3
	}
	if short >= 12 {
		limit /= 2
	}
	limit = limit * max(size, 32*16) / (32 * 16)
	if volume < int64(n*size)/32 {
		limit *= 2
	}
	if n >= limit {
		return 1
	}
	if short >= 4 || size <= 32*4 {
		return 2
	}
	return 0
}
