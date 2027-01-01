package main

import "math/bits"

// Use observed byte frequencies to estimate how often even the rarest
// sampled pair in a term might trigger verification. All engines are exact.
func chooseBP(files, words [][]byte) int {
	n := len(words)
	if n < 24 || len(files) == 0 {
		return 0
	}
	var freq [256]int
	total := 0
	for i := 0; i < 8; i++ {
		d := files[(2*i+1)*len(files)/16]
		size := min(64, len(d))
		start := (len(d) - size) * i / 7
		for _, b := range d[start : start+size] {
			freq[b]++
		}
		total += size
	}
	if total < 64 {
		return 0
	}

	sample := min(48, n)
	short, absent, mass, budget := 0, 0, 0, sample
	var prefixes uint64
	for i := 0; i < sample; i++ {
		w := words[(2*i+1)*n/(2*sample)]
		k := len(w)
		if k <= 4 {
			short++
		}
		budget += min(k/16, 3) // Allow more probes to avoid building long trie paths.
		cost := freq[w[0]] * total
		if k >= 2 {
			prefixes |= uint64(1) << ((w[0]*37 + w[1]) & 63)
			cost = min(freq[w[0]]*freq[w[1]], freq[w[k-2]]*freq[w[k-1]])
			if k > 4 {
				cost = min(cost, freq[w[k/2-1]]*freq[w[k/2]])
			}
		}
		if cost == 0 {
			absent++
		}
		mass += cost
	}
	if absent*2 >= sample {
		return 0
	}

	// Prefer the trie for many shared starts or roughly one candidate
	// per four positions for short terms. Favor the pair scan below that load.
	shared := n >= 240 && 4*bits.OnesCount64(prefixes) <= sample
	if shared || 4*int64(n)*int64(mass) >= int64(budget*total*total) {
		return 1
	}
	if 3*short >= sample {
		return 2
	}
	return 0
}
