package main

func bucketBW(a, b byte) uint32 {
	return (uint32(a)<<8 | uint32(b)) * 2654435761 >> 20
}

// Estimate how often unrelated text would trigger a verification.
// A rare pair anywhere can protect the pair index, while a strided
// scan needs a selective anchor in each alignment. Counts are proxies
// because buckets can collide and matched terms can retire early.
func chooseBW(files, words [][]byte) int {
	const sample = 48
	n := len(words)
	if n <= sample || len(files) == 0 {
		return 0
	}
	var freq [4096]byte
	pairs := 0
	for i := 0; i < 32; i++ {
		d := files[(32*i+11*i%32)*len(files)/(32*32)]
		start := max(0, len(d)-33) * (13 * i % 32) / 31
		for j := start + 1; j < min(len(d), start+33); j++ {
			p := &freq[bucketBW(d[j-1], d[j])]
			if *p < 255 {
				*p += 1
			}
			pairs++
		}
	}
	if pairs == 0 {
		return 0
	}
	rare, aligned, short := 0, 0, 0
	for i := 0; i < sample; i++ {
		// Stagger the sample within each slice of the term list.
		w := words[(i*sample+17*i%sample)*n/(sample*sample)]
		if len(w) < 5 {
			short++
		}
		if len(w) <= 2 {
			continue // an exact pair needs no further verification
		}
		best := [3]int{255, 255, 255}
		for j := 0; j+1 < len(w); j++ {
			if j == 6 && len(w) > 13 {
				j = len(w) - 7 // at most six pairs at either end
			}
			best[j%3] = min(best[j%3], int(freq[bucketBW(w[j], w[j+1])]))
		}
		low := min(best[0], best[1], best[2])
		rare += low
		if len(w) == 3 {
			best[2] = (best[0] + best[1]) / 2 // only two possible alignments
		}
		aligned += best[0] + best[1] + best[2]
	}
	unit := pairs * sample
	// Prefer the trie at half a probe per byte even for the best pair.
	if 2*n*rare >= unit {
		return 1
	}
	// One pair avoids extra alignments when their mean reaches one probe per byte.
	if 2*short >= sample || n*aligned >= 3*unit {
		return 2
	}
	return 0
}
