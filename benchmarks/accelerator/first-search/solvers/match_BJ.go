package main

import "bytes"

type anchorBJ struct{ index, offset int }

type bucketBJ struct {
	terms         []anchorBJ
	file, active  int
	visits, first int
}

// The high bits of a product mix all three bytes. A tag is only a filter.
func tagBJ(b []byte) uint16 {
	x := uint32(b[2])<<16 | uint32(b[1])<<8 | uint32(b[0])
	return uint16((x * 0x9e3779b1) >> 16)
}

type gateBJ struct {
	bucket       uint16
	back, weight uint8
}

// Keep a contiguous active prefix for this file. The next file can reuse
// the same entries in any order, without resetting every bucket.
func (g *bucketBJ) verifyBJ(file, pos int, text []byte, words [][]byte, row []uint64) int {
	if g.file != file {
		g.file, g.active, g.visits = file, len(g.terms), 0
	}
	if g.active == 0 {
		return 0
	}
	// If the same tag arrives in a dense burst, finish its unresolved
	// searches directly. Earlier candidate starts have already been tested.
	if g.visits == 0 {
		g.first = pos
	}
	g.visits = (g.visits + 1) & 15
	dense := g.visits == 0 && pos-g.first < 512
	before := g.active
	for i := 0; i < g.active; {
		term := g.terms[i]
		w := words[term.index]
		start := pos - term.offset
		end := start + len(w)
		found := false
		if dense {
			found = bytes.Contains(text[max(0, start):], w)
		} else if end <= len(text) {
			if start < 0 || !bytes.Equal(text[start:end], w) {
				i++
				continue
			}
			found = true
		}
		// A match, a completed suffix search or a start beyond the last
		// possible fit makes this term unnecessary for the rest of the file.
		if found {
			row[term.index>>6] |= uint64(1) << (term.index & 63)
		}
		g.active--
		g.terms[i], g.terms[g.active] = g.terms[g.active], term
	}
	return before - g.active
}

func directBJ(files, words [][]byte, ids []int, out []uint64, stride int) {
	for f, text := range files {
		row := out[f*stride : (f+1)*stride]
		for _, id := range ids {
			if bytes.Contains(text, words[id]) {
				row[id>>6] |= uint64(1) << (id & 63)
			}
		}
	}
}

// One- and two-byte terms use exact keys, each stamped with a file number.
func shortBJ(files, words [][]byte, ids []int, out []uint64, stride int) {
	if len(ids) == 0 {
		return
	}
	if len(ids) <= 8 {
		directBJ(files, words, ids, out, stride)
		return
	}
	var singles [256]uint16
	var pairs []uint16
	for _, id := range ids {
		if len(words[id]) == 2 {
			pairs = make([]uint16, 65536)
			break
		}
	}
	for f, text := range files {
		mark := uint16(f + 1)
		if len(text) == 0 {
			continue
		}
		if pairs != nil {
			singles[text[0]] = mark
			for i := 1; i < len(text); i++ {
				singles[text[i]] = mark
				pairs[uint16(text[i-1])<<8|uint16(text[i])] = mark
			}
		} else {
			for _, b := range text {
				singles[b] = mark
			}
		}
		for _, id := range ids {
			w := words[id]
			hit := singles[w[0]]
			if len(w) == 2 {
				hit = pairs[uint16(w[0])<<8|uint16(w[1])]
			}
			if hit == mark {
				out[f*stride+id/64] |= uint64(1) << (id & 63)
			}
		}
	}
}

func matchBJ(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	size, largest := 0, 0
	for _, f := range files {
		size += len(f)
		largest = max(largest, len(f))
	}
	if size == 0 {
		return out
	}
	var small [12]int
	ids := small[:0]
	if len(words) > len(small) {
		ids = make([]int, 0, len(words))
	}
	tiny := 0
	for id, w := range words {
		if len(w) <= largest {
			ids = append(ids, id)
			if len(w) < 6 {
				tiny++
			}
		}
	}
	if len(ids) <= 12 || size <= 131072/len(ids) {
		directBJ(files, words, ids, out, stride)
		return out
	}
	// Search up to four tiny outliers directly to preserve longer skips.
	cutoff := 3
	if tiny <= 4 {
		cutoff = 6
	}
	var short []int
	long := ids[:0]
	width := 16
	for _, id := range ids {
		if len(words[id]) < cutoff {
			short = append(short, id)
		} else {
			long = append(long, id)
			width = min(width, len(words[id]))
		}
	}
	shortBJ(files, words, short, out, stride)
	if len(long) <= 12 {
		directBJ(files, words, long, out, stride)
		return out
	}

	// Sample a bounded prefix to steer away from frequent three-byte tags.
	// Scores also discourage piling common word prefixes into one bucket.
	mask := uint16(0x3fff)
	if len(long) > 512 {
		mask = 0xffff
	}
	gates := make([]gateBJ, int(mask)+1)
	budget := 4096
	for _, text := range files {
		if budget == 0 {
			break
		}
		limit := min(budget, max(0, len(text)-2))
		for i := 0; i < limit; i++ {
			g := &gates[tagBJ(text[i:])&mask]
			if g.weight < 255 {
				g.weight++
			}
		}
		budget -= limit
	}
	// The final triple of a window starts at width-3. Choose a rarer
	// triple farther right when possible, preserving the maximum jump.
	step := width - 2
	jump := step
	groups := make([]bucketBJ, 1, len(long)+1)
	pool := make([]anchorBJ, len(long))
	for j, id := range long {
		w := words[id]
		offset := step - 1
		best := &gates[tagBJ(w[offset:])&mask]
		for k := offset + 1; k+2 < len(w) && best.weight > 0; k++ {
			g := &gates[tagBJ(w[k:])&mask]
			if g.weight < best.weight {
				best, offset = g, k
			}
		}
		// A highly repetitive tail may have its only useful tag near
		// the start. Shortening the global jump allows such an anchor.
		if best.weight >= 128 {
			for k := 0; k < step-1; k++ {
				g := &gates[tagBJ(w[k:])&mask]
				if g.weight < best.weight {
					best, offset = g, k
				}
			}
			jump = min(jump, offset+1)
		}
		if best.weight < 255 {
			best.weight++
		}
		if best.bucket == 0 {
			best.bucket = uint16(len(groups))
			// Share backing storage for the common single-term buckets.
			groups = append(groups, bucketBJ{terms: pool[j : j : j+1]})
		}
		b := &groups[best.bucket]
		b.terms = append(b.terms, anchorBJ{id, offset})
		// If the observed tag were d positions before a possible anchor,
		// advancing farther than d could miss it. Keep the shortest shift.
		for d := 1; d < jump; d++ {
			g := &gates[tagBJ(w[offset-d:])&mask]
			g.back = max(g.back, uint8(step-d))
		}
	}
	for f, text := range files {
		row := out[f*stride : (f+1)*stride]
		live := len(long)
		for pos := jump - 1; pos+2 < len(text); {
			gate := gates[tagBJ(text[pos:])&mask]
			if gate.bucket != 0 {
				live -= groups[gate.bucket].verifyBJ(f+1, pos, text, words, row)
				if live == 0 {
					break
				}
			}
			if jump == 1 {
				pos++
			} else {
				pos += min(jump, step-int(gate.back))
			}
		}
	}
	return out
}
