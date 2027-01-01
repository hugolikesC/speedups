package main

// Estimate how many terms could start at a typical document byte.
// A trie shares those starts, but building its states is less attractive
// when the terms themselves contain many bytes relative to the documents.
func chooseAY(files, words [][]byte) int {
	count := len(words)
	if len(files) == 0 || count < 16 {
		return 0
	}

	// Midpoints spread the sample even across a single long document.
	var frequency [256]uint16
	var size int64
	sampled := 0
	for p := 1; p < 32; p += 2 {
		file := files[p*len(files)/32]
		size += int64(len(file))
		if len(file) > 32 {
			start := (len(file) - 32) * p / 32
			file = file[start : start+32]
		}
		sampled += len(file)
		for _, b := range file {
			frequency[b]++
		}
	}
	docBytes := size * int64(len(files)) / 16
	if sampled == 0 || docBytes*int64(count) <= 1<<18 {
		return 0
	}

	// Take adjacent terms together to include alternating lengths.
	n := min(count, 128)
	hits, positions, short := 0, 0, 0
	for i := 0; i < n; i++ {
		j := i
		if count > 128 {
			j = (i/4)*count/32 + i%4
		}
		word := words[j]
		positions += len(word)
		hits += int(frequency[word[0]])
		if len(word) <= 4 {
			short++
		}
	}

	// Short literals limit the stride. Prefer a single pair index for
	// them unless many competing starts make the trie worthwhile.
	threshold, alternative := 16, 0
	if 3*short >= n {
		threshold, alternative = 8, 2
	}
	starts := hits * count / (sampled * n)
	termBytes := int64(positions * count / n)
	if int64(starts) >= int64(threshold)+256*termBytes/docBytes {
		return 1
	}
	return alternative
}
