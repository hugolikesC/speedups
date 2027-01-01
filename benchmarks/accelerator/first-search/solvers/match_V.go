package main

import (
	"bytes"
	"math/bits"
)

// Group one-byte and two-to-three-byte words separately so they
// cannot shorten the safe skips for the main four-byte search.
func matchV(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	if len(files) == 0 {
		return out
	}
	if len(words) <= 8 {
		for i, file := range files {
			for j, w := range words {
				if bytes.Contains(file, w) {
					out[i] |= 1 << uint(j)
				}
			}
		}
		return out
	}
	total, longest := 0, 0
	for _, file := range files {
		total += len(file)
		longest = max(longest, len(file))
	}
	var groups [3][]uint16
	for id, w := range words {
		if len(w) > longest {
			continue
		}
		g := 2
		if len(w) == 1 {
			g = 0
		} else if len(w) < 4 {
			g = 1
		}
		groups[g] = append(groups[g], uint16(id))
	}
	for g, ids := range groups {
		if len(ids) == 0 {
			continue
		}
		if len(ids) <= 5 || int64(len(ids))*int64(total+16*len(files)) < 24576 {
			for i, file := range files {
				row := out[i*stride:]
				for _, j := range ids {
					if bytes.Contains(file, words[j]) {
						row[j>>6] |= 1 << (j & 63)
					}
				}
			}
			continue
		}
		searchV(files, words, ids, out, stride, 1<<g, total)
	}
	return out
}

// Each term has one anchor. Equal anchors share a linked list and
// only its head needs to track progress within the current document.
type anchorV struct {
	code             uint32
	id, offset, next uint16
	file, budget     uint16
	collision        bool
}

// The high bits select a bin. Retain the entire code as a second
// filter and verify the full literal before setting any output bit.
func gramV(s []byte, width int) uint32 {
	if width == 4 {
		_ = s[3]
		v := uint32(s[0]) | uint32(s[1])<<8 | uint32(s[2])<<16 | uint32(s[3])<<24
		return v * 0x9e3779b1
	}
	if width == 2 {
		return uint32(s[0])<<24 | uint32(s[1])<<16
	}
	return uint32(s[0]) << 24
}

// The low 13 bits are a one-based head index. The remaining three
// reduce the default step by at most seven positions.
const headMaskV uint16 = 8191

func searchV(files, words [][]byte, ids []uint16, out []uint64, stride, width, total int) {
	power := min(16, 5+bits.Len(uint(len(ids))))
	if width < 4 {
		power = 8 * width
	}
	shift := uint(32 - power)
	bins := make([]uint16, 1<<power)
	terms := make([]anchorV, len(ids)+1)

	// Sample a bounded number of grams to avoid common boilerplate.
	// Under the input limits the counters see fewer than 32768 samples.
	sample := width > 1 && total >= 16384
	if sample {
		step := total / 8192
		for _, f := range files {
			for i := 0; i <= len(f)-width; i += step {
				bins[gramV(f[i:], width)>>shift]++
			}
		}
	}
	jump := 8
	for k, id := range ids {
		w := words[id]
		pos := len(w) - width
		key := gramV(w[pos:], width)
		freq := bins[key>>shift]
		for p := pos - 1; p >= 0 && freq > 0; p-- {
			v := gramV(w[p:], width)
			if n := bins[v>>shift]; n < freq {
				pos, key, freq = p, v, n
			}
		}
		terms[k+1] = anchorV{code: key, offset: uint16(pos), id: id}
		jump = min(jump, pos+1)
	}
	if sample {
		clear(bins)
	}

	// Only different codes in the same bin need a secondary map.
	// A possible anchor d bytes ahead implies the current gram
	// equals its d-byte predecessor. Collisions only shorten skips.
	var extra map[uint32]uint16
	active := 0
	for k := 1; k < len(terms); k++ {
		q := &terms[k]
		bin := q.code >> shift
		h := bins[bin] & headMaskV
		if h == 0 {
			bins[bin] |= uint16(k)
			active++
		} else {
			if terms[h].code != q.code {
				terms[h].collision = true
				if extra == nil {
					extra = make(map[uint32]uint16)
				}
				h = extra[q.code]
				if h == 0 {
					extra[q.code] = uint16(k)
					active++
				}
			}
			if h != 0 {
				q.next = terms[h].next
				terms[h].next = uint16(k)
			}
		}
		w := words[q.id]
		for d := 1; d < jump; d++ {
			b := gramV(w[int(q.offset)-d:], width) >> shift
			reduce := uint16(jump-d) << 13
			if bins[b] < reduce {
				bins[b] = bins[b]&headMaskV | reduce
			}
		}
	}

	for i, f := range files {
		epoch := uint16(i + 1)
		row := out[i*stride : (i+1)*stride]
		pending := active
		// No anchor starts before jump-1. Never carry a partial
		// window, a match or a depleted search budget across files.
		for pos := jump - 1; pos <= len(f)-width; {
			key := gramV(f[pos:], width)
			tag := bins[key>>shift]
			if tag == 0 {
				pos += jump
				continue
			}
			h := tag & headMaskV
			if h != 0 {
				if terms[h].code != key {
					if terms[h].collision {
						h = extra[key]
					} else {
						h = 0
					}
				}
				if h != 0 && (terms[h].file != epoch || terms[h].budget != 0) &&
					visitV(f, words, row, terms, h, epoch, pos) {
					pending--
					if pending == 0 {
						break
					}
				}
			}
			pos += jump - int(tag>>13)
		}
	}
}

func visitV(f []byte, words [][]byte, row []uint64, terms []anchorV, h, epoch uint16, pos int) bool {
	head := &terms[h]
	if head.file != epoch {
		head.file = epoch
		head.budget = uint16(8 + (len(f) >> 13))
	}
	head.budget--
	done := true
	for j := h; j != 0; j = terms[j].next {
		q := &terms[j]
		slot := q.id >> 6
		bit := uint64(1) << (q.id & 63)
		if row[slot]&bit != 0 {
			continue
		}
		w := words[q.id]
		start := pos - int(q.offset)
		end := start + len(w)
		if end > len(f) || len(w) > len(f) {
			continue
		}
		if start >= 0 && f[start] == w[0] && f[end-1] == w[len(w)-1] && bytes.Equal(f[start:end], w) {
			row[slot] |= bit
		} else if head.budget != 0 {
			done = false
		} else if bytes.Contains(f[max(0, start+1):], w) {
			// A frequent anchor is a poor filter. Earlier starts were
			// already ruled out, so search the untested suffix once.
			row[slot] |= bit
		}
	}
	if done {
		head.budget = 0
	}
	return done
}
