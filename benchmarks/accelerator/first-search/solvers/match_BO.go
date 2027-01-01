package main

import (
	"bytes"
	"math/bits"
)

func matchBO(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	if len(files) == 0 || len(words) <= 8 {
		for i, f := range files {
			for j, w := range words {
				if bytes.Contains(f, w) {
					out[i] |= 1 << j
				}
			}
		}
		return out
	}

	longest, volume := 0, 0
	for _, f := range files {
		longest = max(longest, len(f))
		volume += len(f) + 8
	}
	var parts [3][]int
	shortest := [3]int{1024, 1024, 1024}
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		k := min(2, bits.Len(uint(len(w)))-1)
		parts[k] = append(parts[k], j)
		shortest[k] = min(shortest[k], len(w))
	}
	for k, ids := range parts {
		if len(ids) == 0 {
			continue
		}
		if len(ids) <= 5 || int64(volume)*int64(len(ids)) < 32768 {
			for i, f := range files {
				for _, j := range ids {
					if bytes.Contains(f, words[j]) {
						out[i*stride+j/64] |= 1 << (j % 64)
					}
				}
			}
		} else if k == 0 {
			singlesBO(files, words, ids, out, stride)
		} else {
			scanBO(files, words, ids, out, stride, shortest[k])
		}
	}
	return out
}

func singlesBO(files, words [][]byte, ids []int, out []uint64, stride int) {
	var positions [256][]int
	for _, j := range ids {
		b := words[j][0]
		positions[b] = append(positions[b], j)
	}
	var seen [256]int
	for i, f := range files {
		left := len(ids)
		for _, b := range f {
			if seen[b] == i+1 {
				continue
			}
			seen[b] = i + 1
			for _, j := range positions[b] {
				out[i*stride+j/64] |= 1 << (j % 64)
			}
			left -= len(positions[b])
			if left == 0 {
				break
			}
		}
	}
}

// Exact two-, three- or four-byte suffix ending just before end.
func tailBO(s []byte, end, width int) uint32 {
	b := s[end-width : end]
	if width == 4 {
		return uint32(b[0]) | uint32(b[1])<<8 | uint32(b[2])<<16 | uint32(b[3])<<24
	}
	v := uint32(b[0]) | uint32(b[1])<<8
	if width == 3 {
		v |= uint32(b[2]) << 16
	}
	return v
}

type bucketBO struct {
	first, size, epoch, pending, probes, last int
	warm, tried                               bool
	lengths                                   []int
}

type indexBO struct {
	words           [][]byte
	next, duplicate []int
	full            map[string]int
}

// Each bit d in the filter says a word could end d bytes after
// this sample. Overlapping samples within each word cover all offsets,
// so the document loop can always advance by a fixed block size.
func scanBO(files, words [][]byte, ids []int, out []uint64, stride, shortest int) {
	width := min(4, max(2, shortest-1))
	block := min(8, shortest-width+1)
	power := min(16, bits.Len(uint(len(ids)*block))+5)
	shift := uint(32 - power)
	accept := make([]byte, 1<<power)
	const spreadBO uint32 = 0x9e3779b9
	groups := make(map[uint32]int, len(ids))
	buckets := make([]bucketBO, len(ids)+1)
	idx := indexBO{words: words, next: make([]int, len(words)+1)}
	for _, j := range ids {
		w := words[j]
		suffix := tailBO(w, len(w), width)
		num := groups[suffix]
		if num == 0 {
			num = len(groups) + 1
			groups[suffix] = num
		}
		b := &buckets[num]
		idx.next[j+1], b.first = b.first, j+1
		b.size++
		for d := 0; d < block; d++ {
			v := tailBO(w, len(w)-d, width)
			accept[v*spreadBO>>shift] |= 1 << d
		}
	}
	for i, f := range files {
		row := out[i*stride : (i+1)*stride]
		live := len(groups)
		for base := shortest; base <= len(f) && live != 0; base += block {
			v := tailBO(f, base, width)
			mask := accept[v*spreadBO>>shift]
			for mask != 0 {
				d := bits.TrailingZeros8(mask)
				mask &= mask - 1
				end := base + d
				if end > len(f) {
					break
				}
				if d != 0 {
					v = tailBO(f, end, width)
				}
				g := groups[v]
				if g == 0 {
					continue
				}
				b := &buckets[g]
				if b.epoch != i+1 {
					b.epoch, b.pending, b.probes, b.last = i+1, b.size, 0, 0
				}
				last := b.last
				b.last, b.probes = end, b.probes+1
				// Equal 1024-byte histories cover every possible word.
				// While the copies agree, each end repeats an earlier one.
				if b.probes&31 == 0 && last >= 1024 && end < len(f) && f[last] == f[end] &&
					bytes.Equal(f[last-1024:last], f[end-1024:end]) {
					for end < len(f) && f[last] == f[end] {
						last++
						end++
					}
					base = end + 1 - block
					break
				}
				if b.pending != 0 {
					idx.verifyBO(b, f, end, row)
					if b.pending == 0 {
						live--
					}
				}
			}
		}
	}
}

// Invest in an exact string index only for a recurring, crowded
// suffix where a few length probes replace a long list of comparisons.
func (idx *indexBO) refineBO(b *bucketBO) {
	b.tried = true
	var seen [1025]bool
	var sizes [8]int
	k := 0
	for p := b.first; p != 0; p = idx.next[p] {
		n := len(idx.words[p-1])
		if seen[n] {
			continue
		}
		if k == len(sizes) || (k+1)*3 > b.size {
			return
		}
		seen[n], sizes[k] = true, n
		k++
	}
	b.lengths = append([]int(nil), sizes[:k]...)
	if idx.full == nil {
		idx.full, idx.duplicate = make(map[string]int), make([]int, len(idx.next))
	}
	for p := b.first; p != 0; p = idx.next[p] {
		key := string(idx.words[p-1])
		idx.duplicate[p] = idx.full[key]
		idx.full[key] = p
	}
}

func (idx *indexBO) verifyBO(b *bucketBO, f []byte, end int, row []uint64) {
	if b.size >= 8 && b.warm && !b.tried {
		idx.refineBO(b)
	}
	b.warm = true
	if len(b.lengths) != 0 {
		for _, n := range b.lengths {
			if n > end {
				continue
			}
			for p := idx.full[string(f[end-n:end])]; p != 0; p = idx.duplicate[p] {
				j := p - 1
				bit := uint64(1) << (j % 64)
				if row[j/64]&bit != 0 {
					break
				}
				row[j/64] |= bit
				b.pending--
			}
		}
		return
	}

	// With frequent false starts, finish each unresolved literal
	// using the library. All earlier end positions have been tested.
	finish := b.probes >= 8+(len(f)-end)/2048
	for p := b.first; p != 0; p = idx.next[p] {
		j := p - 1
		bit := uint64(1) << (j % 64)
		if row[j/64]&bit != 0 {
			continue
		}
		w := idx.words[j]
		if finish {
			if bytes.Contains(f[max(0, end-len(w)):], w) {
				row[j/64] |= bit
			}
		} else if bytes.HasSuffix(f[:end], w) {
			row[j/64] |= bit
			b.pending--
		}
	}
	if finish {
		b.pending = 0
	}
}
