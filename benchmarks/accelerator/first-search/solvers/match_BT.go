package main

import (
	"bytes"
	"math/bits"
	"slices"
)

// A bit in each presence mask represents one of 64 windows. A window
// is always a slice of a single file. Masks 1..256 are exact byte tests,
// followed by slots for just the adjacent pairs and quads of interest.
type filterBT struct {
	single bool
	pairs  []uint16
	quads  []uint32
	seen   []uint64
}

type probeBT struct {
	word  int
	slots [6]uint16
}

type windowBT struct {
	data []byte
	file int
}

// Mix two adjacent pairs. The upper 16 bits select a bucket and the
// lower bits are a tag to avoid most writes for unrelated text.
func quadBT(s []byte) uint32 {
	_ = s[3]
	v := uint32(s[0]) | uint32(s[1])<<8 | uint32(s[2])<<16 | uint32(s[3])<<24
	return v * 0x9e3779b1
}

func (f *filterBT) slotBT() uint16 {
	i := len(f.seen)
	f.seen = append(f.seen, 0)
	return uint16(i) // 257 + 6*4096 fits
}

func (f *filterBT) probeBT(j int, w []byte) probeBT {
	p := probeBT{word: j}
	switch len(w) {
	case 1:
		f.single = true
		p.slots[0] = 1 + uint16(w[0])
	case 2, 3:
		if f.pairs == nil {
			f.pairs = make([]uint16, 1<<16)
		}
		for i := 0; i < len(w)-1; i++ {
			key := uint16(w[i]) | uint16(w[i+1])<<8
			if f.pairs[key] == 0 {
				f.pairs[key] = f.slotBT()
			}
			p.slots[i] = f.pairs[key]
		}
	default:
		if f.quads == nil {
			f.quads = make([]uint32, 1<<16)
		}
		count := 0
		add := func(start int) {
			h := quadBT(w[start:])
			bucket := &f.quads[h>>16]
			if *bucket == 0 {
				*bucket = uint32(f.slotBT())<<16 | (h & 0xffff)
			} else if uint16(*bucket) != uint16(h) {
				// A wildcard accepts every tag in a colliding bucket.
				*bucket |= 0xffff
			}
			id := uint16(*bucket >> 16)
			if !slices.Contains(p.slots[:count], id) {
				p.slots[count] = id
				count++
			}
		}
		// Spread probes across long literals. If the samples repeat,
		// use any remaining slots for distinct interior quads.
		last := len(w) - 4
		if last >= len(p.slots) {
			for _, i := range [...]int{last, 0, last / 2, last / 3, 2 * last / 3} {
				add(i)
			}
		}
		for i := last; i >= 0 && count < len(p.slots); i-- {
			add(i)
		}
	}
	return p
}

func (f *filterBT) markBT(data []byte, bit uint64) {
	masks := f.seen
	if f.single {
		for _, b := range data {
			masks[int(b)+1] |= bit
		}
	}
	if f.pairs != nil {
		for i := 0; i+1 < len(data); i++ {
			slot := f.pairs[uint16(data[i])|uint16(data[i+1])<<8]
			if slot != 0 {
				masks[slot] |= bit
			}
		}
	}
	if f.quads != nil {
		for i := 0; i+3 < len(data); i++ {
			h := quadBT(data[i:])
			entry := f.quads[h>>16]
			if entry != 0 && (uint16(entry) == uint16(h) || uint16(entry) == 0xffff) {
				masks[entry>>16] |= bit
			}
		}
	}
}

func setBT(row []uint64, j int, next []int) {
	for {
		row[j>>6] |= uint64(1) << uint(j&63)
		j = next[j]
		if j == 0 {
			return
		}
	}
}

func (f *filterBT) runBT(windows []windowBT, probes []probeBT, words [][]byte, next, found []int, out []uint64, stride int) {
	clear(f.seen)
	for i, w := range windows {
		f.markBT(w.data, uint64(1)<<uint(i))
	}
	singleFile := windows[0].file == windows[len(windows)-1].file
	for _, p := range probes {
		candidates := f.seen[p.slots[0]]
		for _, slot := range p.slots[1:] {
			if candidates == 0 || slot == 0 {
				break
			}
			candidates &= f.seen[slot]
		}
		j := p.word
		for candidates != 0 {
			i := bits.TrailingZeros64(candidates)
			candidates &= candidates - 1
			w := windows[i]
			row := out[w.file*stride:]
			if row[j>>6]&(uint64(1)<<uint(j&63)) == 0 {
				// Only single bytes and complete pairs prove a match.
				if len(words[j]) > 2 && !bytes.Contains(w.data, words[j]) {
					continue
				}
				setBT(row, j, next)
				found[w.file]++
			}
			if singleFile {
				break
			}
		}
	}
}

func matchBT(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	size, longest := 0, 0
	for _, file := range files {
		size += len(file)
		longest = max(longest, len(file))
	}
	if longest == 0 {
		return out
	}
	// Avoid index allocation when only a few searches are needed.
	if len(words) < 16 || size+16*len(files) < max(4096, (1<<20)/len(words)) {
		for i, data := range files {
			if len(data) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(data, w) {
					out[i*stride+j/64] |= uint64(1) << uint(j&63)
				}
			}
		}
		return out
	}

	// Keep duplicate output positions in chains rooted at the first
	// occurrence. A successor always has a positive index.
	heads := make(map[string]int, len(words))
	next := make([]int, len(words))
	unique := make([]int, 0, len(words))
	// Classes are one byte, two or three bytes, and longer words.
	var counts [3]int
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		if root, ok := heads[string(w)]; ok {
			next[j], next[root] = next[root], j
			continue
		}
		heads[string(w)] = j
		unique = append(unique, j)
		counts[min(len(w)/2, 2)]++
	}
	var f filterBT
	f.seen = make([]uint64, 257, 257+6*len(unique))
	probes := make([]probeBT, 0, len(unique))
	shortest, widest := longest, 0
	for _, j := range unique {
		w := words[j]
		// A sparse length class rarely justifies a separate byte pass.
		class := min(len(w)/2, 2)
		if len(unique) < 16 || counts[class] < [3]int{12, 4, 4}[class] {
			for i, data := range files {
				if bytes.Contains(data, w) {
					setBT(out[i*stride:], j, next)
				}
			}
			continue
		}
		probes = append(probes, f.probeBT(j, w))
		shortest, widest = min(shortest, len(w)), max(widest, len(w))
	}
	if len(probes) == 0 {
		return out
	}

	// Each start in a block has room for the longest possible term.
	// Limit overlap to one less than that length and never copy data.
	const block = 4096
	var batch [64]windowBT
	used := 0
	found := make([]int, len(files))
	for i, data := range files {
		for start := 0; start+shortest <= len(data) && found[i] < len(probes); start += block {
			end := min(len(data), start+block+widest-1)
			batch[used] = windowBT{data[start:end], i}
			used++
			// Give very long files a chance to finish in their first block.
			if used == len(batch) || start == 0 && len(data) >= block*16 {
				f.runBT(batch[:used], probes, words, next, found, out, stride)
				used = 0
			}
			if end == len(data) {
				break
			}
		}
	}
	if used > 0 {
		f.runBT(batch[:used], probes, words, next, found, out, stride)
	}
	return out
}
