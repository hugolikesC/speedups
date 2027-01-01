package main

import (
	"bytes"
	"math/bits"
)

// One allocation holds two slices of cells. In the directory a cell
// stores the first candidate, the reduction in the safe shift, and a
// visit count. In a candidate it stores the next term, its anchor
// offset, and the exact bytes of the anchor. Term indices are one-based.
type cellCR struct {
	next, pos uint16
	tag       uint32
}

type passCR struct {
	buckets, terms     []cellCR
	width, jump, count int
	shift              uint
}

// Pack one to four bytes without losing information. The directory
// can have collisions, so its index alone never establishes a match.
func fourCR(p []byte) uint32 {
	_ = p[3]
	return uint32(p[0]) | uint32(p[1])<<8 | uint32(p[2])<<16 | uint32(p[3])<<24
}

func gramCR(p []byte, n int) uint32 {
	if n == 4 {
		return fourCR(p)
	}
	if n == 3 {
		_ = p[2]
		return uint32(p[0]) | uint32(p[1])<<8 | uint32(p[2])<<16
	}
	if n == 2 {
		_ = p[1]
		return uint32(p[0]) | uint32(p[1])<<8
	}
	return uint32(p[0])
}

func (p *passCR) indexCR(key uint32) uint32 { return (key * 0x9e3779b1) >> p.shift }

// Short words are their own anchors. On longer ones prefer a window
// that is rare in a bounded sample and has few candidates so far.
// Sampling influences work only. All positive results are verified.
func (p *passCR) buildCR(files, words [][]byte, longest, shortest, volume int) {
	q := p.width
	if q == 4 {
		budget := min(4096, 16*p.count, volume/8)
		for _, file := range files {
			n := min(budget, max(0, len(file)-3))
			for j := 0; j < n; j++ {
				p.buckets[p.indexCR(fourCR(file[j:]))].tag++
			}
			budget -= n
			if budget == 0 {
				break
			}
		}
	}
	// A lookback of k permits shifts of up to k+1 columns. Favor
	// late anchors, but shorten the lookback for a very common suffix.
	back := min(31, shortest-q)
	for j, w := range words {
		if len(w) > longest || min(len(w), 4) != q {
			continue
		}
		at := len(w) - q
		key := gramCR(w[at:], q)
		b := &p.buckets[p.indexCR(key)]
		for k := at - 1; k >= 0 && b.tag != 0; k-- {
			if k < back && b.tag < 16 {
				break
			}
			t := gramCR(w[k:], q)
			other := &p.buckets[p.indexCR(t)]
			if other.tag < b.tag {
				at, key, b = k, t, other
			}
		}
		back = min(back, at)
		p.terms[j+1] = cellCR{b.next, uint16(at), key}
		b.next = uint16(j + 1)
		b.tag++
	}
	p.jump = back + 1
	if back == 0 {
		return
	}
	// If the inspected bytes could occur d positions before any
	// anchor, the next inspection must be no farther than d. A hash
	// collision here only shortens the jump.
	for j, w := range words {
		if len(w) > longest || min(len(w), 4) != q {
			continue
		}
		at := int(p.terms[j+1].pos)
		for d := 1; d <= back; d++ {
			b := &p.buckets[p.indexCR(gramCR(w[at-d:], q))]
			b.pos = max(b.pos, uint16(p.jump-d))
		}
	}
}

func (p *passCR) scanCR(file []byte, words [][]byte, row []uint64, epoch uint32) {
	// Repeated candidate hits in a hot bucket can be expensive on
	// highly periodic data. Finish its remaining terms with native
	// literal search once the per-file budget is reached.
	limit := uint32(24 + len(file)/512)
	left := p.count
	var retired uint16
	for i := p.jump - 1; i <= len(file)-p.width && left != 0; {
		var key uint32
		if p.width == 4 {
			key = fourCR(file[i:])
		} else {
			key = gramCR(file[i:], p.width)
		}
		b := &p.buckets[p.indexCR(key)]
		if b.next != 0 {
			// The sample score fits in 16 bits. A nonzero file number
			// replaces it with a fresh counter capped at 32792 visits.
			if b.tag>>16 != epoch {
				b.tag = epoch << 16
			}
			b.tag++
			finish := b.tag&65535 >= limit
			link := &b.next
			for *link != 0 {
				id := *link
				term := &p.terms[id]
				w := words[id-1]
				start := i - int(term.pos)
				found := false
				if finish {
					// All earlier alignments were checked or excluded.
					found = bytes.Contains(file[max(0, start):], w)
				} else if start+len(w) <= len(file) {
					if key != term.tag || start < 0 || !bytes.Equal(file[start:start+len(w)], w) {
						link = &term.next
						continue
					}
					found = true
				}
				// A start already too late can never fit on a later
				// probe. Unlink it just as for a resolved search.
				if found {
					j := id - 1
					row[j>>6] |= uint64(1) << (j & 63)
				}
				left--
				*link = term.next
				term.next = retired
				retired = id
			}
		}
		i += p.jump - int(b.pos)
	}
	// Reinsert only removed terms. No table clears or allocations
	// per file, even when every position matches several terms.
	for retired != 0 {
		term := &p.terms[retired]
		b := &p.buckets[p.indexCR(term.tag)]
		retired, term.next, b.next = term.next, b.next, retired
	}
}

// Approximately sixteen directory cells per term, at least 1024.
func directoryBitsCR(n int) uint { return uint(max(10, 4+bits.Len(uint(n-1)))) }

func matchCR(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	result := make([]uint64, len(files)*stride)
	if len(words) <= 10 {
		for i, file := range files {
			for j, word := range words {
				if bytes.Contains(file, word) {
					result[i] |= uint64(1) << uint(j)
				}
			}
		}
		return result
	}
	longest, volume := 0, 0
	for _, f := range files {
		longest = max(longest, len(f))
		volume += len(f)
	}
	if volume == 0 {
		return result
	}
	var counts, shortest, letters [5]int
	for _, w := range words {
		if len(w) > longest {
			continue
		}
		q := min(4, len(w))
		if counts[q] == 0 || len(w) < shortest[q] {
			shortest[q] = len(w)
		}
		counts[q]++
		letters[q] += len(w)
	}
	// Separate short keys so even a one-byte query cannot disable
	// skips for longer terms. Bypass indexing on small batches.
	largest := 0
	for q, n := range counts {
		if n <= 10 || int64(volume+32*len(files))*int64(n) <= int64(512*n+16*letters[q]) {
			counts[q] = 0
		} else {
			largest = max(largest, n)
		}
	}
	for j, w := range words {
		if len(w) > longest || counts[min(4, len(w))] != 0 {
			continue
		}
		for i, file := range files {
			if bytes.Contains(file, w) {
				result[i*stride+j/64] |= uint64(1) << uint(j&63)
			}
		}
	}
	if largest == 0 {
		return result
	}

	// Up to 65536 directory cells plus 4097 term cells, each eight
	// bytes. The only other allocation is the requested bit matrix.
	arena := make([]cellCR, len(words)+1+(1<<directoryBitsCR(largest)))
	terms, space := arena[:len(words)+1], arena[len(words)+1:]
	used := 0
	for q, n := range counts {
		if n == 0 {
			continue
		}
		width := directoryBitsCR(n)
		buckets := space[:1<<width]
		clear(space[:used])
		used = len(buckets)
		p := passCR{buckets: buckets, terms: terms, count: n, width: q, shift: 32 - width}
		p.buildCR(files, words, longest, shortest[q], volume)
		for i, file := range files {
			if len(file) >= shortest[q] {
				p.scanCR(file, words, result[i*stride:(i+1)*stride], uint32(i+1))
			}
		}
	}
	return result
}
