package main

import "bytes"

// Shared interior triples can crowd anchor buckets, favoring a trie.
// Short literals reduce the benefit of striding even on modest batches.
func chooseBH(files, words [][]byte) int {
	const sample = 48
	n := len(words)
	if n < sample || len(files) == 0 {
		return 0
	}
	// Estimate the input size from at most eight slice lengths.
	step, volume := (len(files)+7)/8, int64(0)
	for i := step / 2; i < len(files); i += step {
		volume += int64(len(files[i]))
	}
	volume *= int64(step)
	if volume*int64(n) <= 256<<10 || volume < int64(n)*4 {
		return 0
	}

	var seen [256]uint64
	short, span, shared, duplicate := 0, 0, 0, 0
	for i := 0; i < sample; i++ {
		// Vary the position in each stratum to avoid periodic sampling.
		lo, hi := i*n/sample, (i+1)*n/sample
		index := lo + (i*17%sample)*(hi-lo)/sample
		word := words[index]
		span += min(40, len(word))
		if len(word) < 5 {
			short++
			continue
		}
		start := max(1, (len(word)-5)/2)
		end := min(len(word)-1, start+5)
		for j := start; j+2 < end; j++ {
			t := uint32(word[j])<<16 | uint32(word[j+1])<<8 | uint32(word[j+2])
			bucket := (t * 2654435761) >> 24
			old := seen[bucket]
			seen[bucket] = uint64(index+1)<<32 | uint64(t)
			other := int(old>>32) - 1
			if other < 0 || other == index || uint32(old) != t {
				continue
			}
			if bytes.Equal(word, words[other]) {
				duplicate++
			} else {
				shared++
			}
			break
		}
	}
	n -= n * duplicate / sample
	if short*3 >= sample && n < 4*sample {
		return 2
	}
	// Longer literals raise the crossover. Shared fragments lower it.
	threshold := 288 + 16*span/sample
	if short*3 >= sample || n*(4*sample) >= threshold*(4*sample-3*shared) {
		return 1
	}
	return 0
}
