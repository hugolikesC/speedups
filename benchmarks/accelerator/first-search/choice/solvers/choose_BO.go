package main

// Stagger the offset by about 0.618 of a block to reduce periodic sampling bias.
func pickBO(i, count, blocks int) int {
	lo, hi := i*count/blocks, (i+1)*count/blocks
	return lo + (hi-lo)*(2531*i%4096)/4096
}

// Rare starting bytes let the trie reject most positions at its root.
// Crowded starts suggest prefix sharing. Long terms raise setup cost.
func chooseBO(files, words [][]byte) int {
	n := len(words)
	if n < 40 || len(files) == 0 {
		return 0
	}
	var starts [256]uint32
	sampled, letters, short := min(n, 128), 0, 0
	for i := 0; i < sampled; i++ {
		w := words[pickBO(i, max(n, 128), 128)]
		starts[w[0]] = (starts[w[0]] + 1) | (1 << 16)
		letters += len(w)
		if len(w) <= 3 {
			short++
		}
	}
	cut := 160 + 16*letters/sampled
	if n >= 2*cut { // Even the highest threshold would select the trie.
		return 1
	}
	if n >= cut/2 {
		// The high half counts possible starts. The low half counts
		// candidate terms across those starts, at most 16 * 24 * 128.
		score, seen, total := uint32(0), 0, 0
		for i := 0; i < 16; i++ {
			d := files[pickBO(i, len(files), 16)]
			total += len(d)
			if len(d) > 24 {
				p := (len(d) - 24) * (11 * i % 16) / 15
				d = d[p : p+24]
			}
			seen += len(d)
			for _, c := range d {
				score += starts[c]
			}
		}
		if seen == 0 {
			return 0
		}
		if 8*int(score>>16) <= seen || 8*int(uint16(score)) >= seen*sampled {
			cut /= 2
		}
		// Double the threshold when estimated text is under 16 times the term bytes.
		if int64(total)*int64(len(files)*sampled) < 16*16*int64(n*letters) {
			cut *= 2
		}
		if n >= cut {
			return 1
		}
	}
	if 3*short >= sampled { // Short terms can take away the stride.
		return 2
	}
	return 0
}
