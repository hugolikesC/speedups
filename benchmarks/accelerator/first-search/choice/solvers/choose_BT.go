package main

// Estimate trie construction from the new suffixes in a small sample.
// Longer independent paths need both more queries to compete with strides
// and more input to repay setup. Short literals leave little room to stride.
func chooseBT(files, words [][]byte) int {
	const sample = 32
	if len(files) == 0 || len(words) < sample {
		return 0
	}

	var text int64
	docs := min(len(files), 16)
	for i := 0; i < docs; i++ {
		text += int64(len(files[(2*i+1)*len(files)/(2*docs)]))
	}
	text = text * int64(len(files)) / int64(docs)
	if text*int64(len(words)) <= 256<<10 {
		return 0
	}

	// Compare one prior term per bucket. On long terms, matching the
	// sampled prefix, length and final byte only suggests a duplicate.
	var last [256]uint16
	distinct, short, nodes := 0, 0, 0
	for i := 0; i < sample; i++ {
		j := i * (len(words) - 1) / (sample - 1)
		w := words[j]
		key := w[0]
		if len(w) > 1 {
			key = key*31 + w[1]
		}
		prev := last[key]
		last[key] = uint16(j + 1)
		shared := 0
		if prev != 0 {
			v := words[prev-1]
			end := min(len(w), len(v), 64)
			for shared < end && w[shared] == v[shared] {
				shared++
			}
			if shared == end && len(w) == len(v) && w[len(w)-1] == v[len(v)-1] {
				continue
			}
		}
		distinct++
		if len(w) <= 3 {
			short++
		}
		// Charge one terminal plus new edges beyond the two-byte lookup.
		nodes += 1 + max(0, len(w)-max(shared, 2))
	}

	batch := len(words) * distinct / sample
	setup := len(words) * nodes / sample
	// Budget 16 input bytes per node and raise the query threshold for longer paths.
	if batch >= 128+16*nodes/distinct && text >= 16*int64(setup) {
		return 1
	}
	if short*3 >= distinct {
		return 2
	}
	return 0
}
