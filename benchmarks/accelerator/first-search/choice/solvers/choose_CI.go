package main

import "bytes"

// Short terms limit the stride. Duplicates share trie paths.
func chooseCI(files, words [][]byte) int {
	n := len(words)
	if n <= 16 {
		return 0
	}
	if len(files) <= 8 {
		total := 0
		for _, file := range files {
			total += len(file)
		}
		if total <= 1024 {
			return 0
		}
	}
	if n >= 1024 {
		return 1 // Even the cheapest weight reaches the trie threshold.
	}

	var seen [128]uint16
	sample := min(n, 64)
	cost, singles, short := 0, 0, 0
	for j := 0; j < sample; j++ {
		i := j
		if n > 64 {
			// Vary the offset within each disjoint stratum to avoid periodic bias.
			i = (j * n >> 6) + (((37*j + 11) & 63) * (n >> 6) >> 6)
		}
		w := words[i]
		k := len(w)
		switch {
		case k == 1:
			singles++
			cost += 8
		case k <= 3:
			short++
			cost += 4
		case k < 16:
			cost += 2
		default:
			cost++
		}
		if n*12 < 1024 { // Even all duplicates cannot reach the cost cutoff.
			continue
		}
		h := uint32(k)<<24 | uint32(w[0])<<16 | uint32(w[k/2])<<8 | uint32(w[k-1])
		slot := (h * 2654435761) >> 25
		if prev := seen[slot]; prev != 0 && bytes.Equal(words[prev-1], w) {
			cost += 4
		}
		seen[slot] = uint16(i + 1)
	}
	if 8*singles >= sample || n*cost >= 1024*sample {
		return 1
	}
	if 3*short >= sample {
		return 2
	}
	return 0
}
