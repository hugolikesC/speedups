package main

import (
	"bytes"
	"math/bits"
)

// Rare anchors can skip constant spans cheaply unless many terms resemble the padding.
func chooseAN(files, words [][]byte) int {
	n := len(words)
	if n < 32 || len(files) == 0 {
		return 0
	}
	var repeated [256]bool
	var probes, runs, short, size, aligned int
	for i := 0; i < 16; i++ {
		f := files[(2*i+1)*len(files)/32]
		if len(f) < 9 {
			continue
		}
		j := (9 * i & 15) * (len(f) - 8) / 16 // Permute offsets within files.
		probes++
		if bytes.Equal(f[j:j+8], f[j+1:j+9]) {
			repeated[f[j]] = true
			runs++
		}
	}
	if probes == 0 {
		return 0
	}
	padded := runs >= 4 && 2*runs >= probes
	var prefixes uint64
	for i := 0; i < 32; i++ {
		w := words[i*(n-1)/31]
		size += min(len(w), 64)
		if len(w) <= 4 {
			short++
		}
		if len(w) > 1 {
			c := w[0]
			prefixes |= 1 << ((29*c + w[1]) & 63)
			if padded && repeated[c] && w[1] == c && w[len(w)/2] == c && w[len(w)-1] == c {
				aligned++
				if aligned == 4 {
					return 1
				}
			}
		}
	}
	if padded {
		n /= 2
	}
	// Long terms with varied prefixes raise trie cost. Short terms limit stride.
	if size >= 32*16 && bits.OnesCount64(prefixes) >= 20 {
		n /= 4
	}
	if short >= 16 && n < 192 {
		return 2
	}
	if short < 16 && n < 384 {
		return 0
	}
	return 1
}
