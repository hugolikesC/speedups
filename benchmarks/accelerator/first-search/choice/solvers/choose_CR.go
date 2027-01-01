package main

// A trie can help when many terms share prefixes or draw from
// the document alphabet. Charge extra for long paths and avoid building
// one when even a few passes over the terms outweigh the document scan.
func chooseCR(files, words [][]byte) int {
	n := len(words)
	if n < 64 || len(files) == 0 {
		return 0
	}

	// Separate bits mark document bytes, term prefixes and term sketches.
	// All collisions affect only the choice between exact matchers.
	var seen [1024]byte
	var volume int64
	for i := 0; i < 8; i++ {
		d := files[(i*(len(files)-1)+3)/7]
		volume += int64(len(d))
		start := (5 * i & 7) * max(0, len(d)-16) / 7
		for _, c := range d[start:min(start+16, len(d))] {
			seen[c] = 1
		}
	}
	volume = volume * int64(len(files)) / 8
	if volume*int64(n) <= 256<<10 {
		return 0
	}

	pressure, paths, short, size := 0, 0, 0, 0
	for i := 0; i < 64; i++ {
		// Vary the offset within each stratum to sample periodic lists.
		w := words[(64*i+(29*i&63))*n/(64*64)]
		m := len(w)
		a, b, z := w[0], w[m/2], w[m-1]
		p := (31*int(a) + int(w[min(1, m-1)])) & 1023
		tag := (p*97 + int(b)*53 + int(w[max(0, m-2)])*29 + int(z)*7 + m) & 1023
		if seen[tag]&4 != 0 {
			continue
		}
		seen[tag] |= 4
		// A compatible alphabet and a repeated prefix each count once.
		pressure += int(seen[a] & seen[b] & seen[z] & 1)
		pressure += int(seen[a] & (seen[p] >> 1) & 1)
		seen[p] |= 2
		size += m
		paths += min(m/16, 3)
		if m <= 3 {
			short++
		}
	}
	// Require four document bytes per estimated query byte. Start
	// with a threshold of 384 compatible terms, increasing it for
	// up to three full 16-byte blocks per sampled word.
	if volume*16 >= int64(n*size) && n*pressure >= 384*(64+paths) {
		return 1
	}
	// Short literals limit the stride, favoring a single pair per term.
	if short >= 32 {
		return 2
	}
	return 0
}
