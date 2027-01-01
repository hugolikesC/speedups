package main

import (
	"bytes"
	"math/bits"
)

// Word IDs and anchor links start at one. Only the first copy of a
// literal is indexed, but a hit emits every column in its duplicate list.
func emitBH(row []uint64, same []uint16, id uint16) {
	for ; id != 0; id = same[id] {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

type anchorBH struct {
	raw              uint32
	id, offset, next uint16
}

type indexBH struct {
	nodes              []anchorBH
	head               []uint16
	words              [][]byte
	same               []uint16
	width, jump, shift int
	mask               uint32
	removed            uint16
	left, probes       int
	data               []byte
	row                []uint64
}

func fourBH(p []byte) uint32 {
	_ = p[3]
	return uint32(p[0]) | uint32(p[1])<<8 | uint32(p[2])<<16 | uint32(p[3])<<24
}

func windowBH(p []byte) uint32 {
	if len(p) == 4 {
		return fourBH(p)
	}
	v := uint32(p[0]) | uint32(p[1])<<8
	if len(p) == 3 {
		v |= uint32(p[2]) << 16
	}
	return v
}

func slotBH(v uint32, shift int) uint32 { return (v * 2654435761) >> (shift & 31) }

// For each possible alignment of a match, choose one rare window that
// will start on the scan grid. These windows need not be adjacent.
func (p *indexBH) buildBH(files [][]byte, ids []uint16, total int) {
	width, jump := p.width, p.jump
	size := min(16, max(11, bits.Len(uint(len(ids)*jump*32-1))))
	p.shift = 32 - size
	p.mask = ^uint32(0) >> (32 - 8*width)
	p.head = make([]uint16, 1<<size)
	p.nodes = make([]anchorBH, 1, 1+len(ids)*jump)
	scores := make([]uint16, len(p.head))
	sample := max(17, (total>>14)|1)
	for i, d := range files {
		for at := i % sample; at <= len(d)-width; at += sample {
			scores[slotBH(windowBH(d[at:at+width]), p.shift)]++
		}
	}
	for _, id := range ids {
		w := p.words[id-1]
		for residue := 0; residue < jump; residue++ {
			best, raw := residue, windowBH(w[residue:residue+width])
			key := slotBH(raw, p.shift)
			for at := residue + jump; at <= len(w)-width; at += jump {
				v := windowBH(w[at : at+width])
				k := slotBH(v, p.shift)
				if scores[k] < scores[key] {
					best, raw, key = at, v, k
				}
			}
			scores[key]++
			link := uint16(len(p.nodes))
			p.nodes = append(p.nodes, anchorBH{raw, id, uint16(best), p.head[key]})
			p.head[key] = link
		}
	}
}

// Test the actual window before touching a candidate's full bytes. Retire
// other alignments lazily when they next encounter their own window.
func (p *indexBH) probeBH(at int, raw, key uint32) bool {
	for link := &p.head[key]; *link != 0; {
		idx := *link
		a := &p.nodes[idx]
		p.probes++
		if p.probes > 2*at+512 {
			return false
		}
		if a.raw != raw {
			link = &a.next
			continue
		}
		j := a.id - 1
		if p.row[j>>6]&(uint64(1)<<(j&63)) == 0 {
			w := p.words[j]
			start := at - int(a.offset)
			end := start + len(w)
			if start < 0 || end > len(p.data) || p.data[start] != w[0] || p.data[end-1] != w[len(w)-1] {
				link = &a.next
				continue
			}
			p.probes += len(w) >> 4
			if !bytes.Equal(p.data[start:end], w) {
				link = &a.next
				continue
			}
			emitBH(p.row, p.same, a.id)
			p.left--
		}
		*link = a.next
		a.next, p.removed = p.removed, idx
	}
	return true
}

func (p *indexBH) documentBH(d []byte, row []uint64, count int) bool {
	p.data, p.row, p.left, p.probes = d, row, count, 0
	at, jump, mask, shift := 0, p.jump, p.mask, p.shift
	// Two independent loads and lookups per negative branch. The first
	// probe may unlink a head, so the second probe reloads its chain.
	for stop := len(d) - jump - 4; at <= stop; at += 2 * jump {
		u, v := fourBH(d[at:])&mask, fourBH(d[at+jump:])&mask
		a, b := slotBH(u, shift), slotBH(v, shift)
		x, y := p.head[a], p.head[b]
		if x|y == 0 {
			continue
		}
		if x != 0 && !p.probeBH(at, u, a) || y != 0 && !p.probeBH(at+jump, v, b) {
			return false
		}
		if p.left == 0 {
			break
		}
	}
	for ; p.left > 0 && at <= len(d)-p.width; at += jump {
		v := windowBH(d[at : at+p.width])
		if !p.probeBH(at, v, slotBH(v, shift)) {
			return false
		}
	}
	for p.removed != 0 {
		a := &p.nodes[p.removed]
		k := slotBH(a.raw, shift)
		p.removed, a.next, p.head[k] = a.next, p.head[k], p.removed
	}
	return true
}

func scanBH(files, words [][]byte) []uint64 {
	stride, total, longest := (len(words)+63)/64, 0, 0
	out := make([]uint64, stride*len(files))
	for _, d := range files {
		total += len(d)
		longest = max(longest, len(d))
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for i, d := range files {
			if len(d) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(d, w) {
					out[i*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}
	p := indexBH{words: words, same: make([]uint16, len(words)+1)}
	known := make(map[string]uint16, len(words))
	ids := make([]uint16, 0, len(words))
	var sizes [8]int
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := known[string(w)]; first != 0 {
			p.same[id], p.same[first] = p.same[first], id
			continue
		}
		known[string(w)] = id
		sizes[min(7, len(w))]++
		ids = append(ids, id)
	}

	// A few outliers are cheaper to search directly than to force every
	// other term onto a finer grid. Otherwise use a separate byte pass.
	n, minLen, exceptions := len(ids)-sizes[1], 2, 0
	for minLen < 7 && exceptions+sizes[minLen] <= min(4, n/8) {
		exceptions += sizes[minLen]
		minLen++
	}
	var single, seen [256]uint16
	var short []uint16
	keep := ids[:0]
	for _, id := range ids {
		w := words[id-1]
		switch {
		case len(w) == 1 && sizes[1] > 6:
			single[w[0]] = id
		case n <= 12 || len(w) < minLen:
			short = append(short, id)
		default:
			keep = append(keep, id)
		}
	}
	ids = keep
	if sizes[1] > 6 || len(short) > 0 {
		for i, d := range files {
			for _, id := range short {
				if bytes.Contains(d, words[id-1]) {
					emitBH(out[i*stride:], p.same, id)
				}
			}
			if sizes[1] <= 6 {
				continue
			}
			stamp, left := uint16(i+1), sizes[1]
			for _, c := range d {
				if id := single[c]; id != 0 && seen[c] != stamp {
					emitBH(out[i*stride:], p.same, id)
					seen[c] = stamp
					left--
					if left == 0 {
						break
					}
				}
			}
		}
	}
	if len(ids) == 0 {
		return out
	}
	p.width = min(4, max(2, minLen-1))
	p.jump = minLen - p.width + 1
	p.buildBH(files, ids, total)
	for i, d := range files {
		if len(d) >= minLen && !p.documentBH(d, out[i*stride:(i+1)*stride], len(ids)) {
			// Earlier rows are final. Replaying this one only sets bits.
			p.replayBH(files[i:], ids, out[i*stride:], stride)
			break
		}
	}
	return out
}

// On excessive probes switch to a suffix-linked trie. Only branching
// states need a dense table, and there are fewer such states than terms.
type stateBH struct {
	table                        *[256]int32
	first, sibling, fail, suffix int32
	id, stamp                    uint16
	label                        byte
}

func edgeBH(t []stateBH, s int32, c byte) int32 {
	if table := t[s].table; table != nil {
		return table[c]
	}
	if u := t[s].first; u != 0 && t[u].label == c {
		return u
	}
	return 0
}

func advanceBH(t []stateBH, s int32, c byte) int32 {
	for {
		if u := edgeBH(t, s, c); u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func (p *indexBH) replayBH(files [][]byte, ids []uint16, out []uint64, stride int) {
	capacity := 1
	for _, id := range ids {
		capacity += len(p.words[id-1])
	}
	t := make([]stateBH, 1, capacity)
	for _, id := range ids {
		var s int32
		for _, c := range p.words[id-1] {
			u := edgeBH(t, s, c)
			if u == 0 {
				u = int32(len(t))
				prev := t[s].first
				t = append(t, stateBH{label: c, sibling: prev})
				if prev != 0 {
					if t[s].table == nil {
						t[s].table = new([256]int32)
						t[s].table[t[prev].label] = prev
					}
					t[s].table[c] = u
				}
				t[s].first = u
			}
			s = u
		}
		t[s].id = id
	}
	queue := make([]int32, 1, len(t))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := t[s].first; u != 0; u = t[u].sibling {
			queue = append(queue, u)
			if s != 0 {
				f := advanceBH(t, t[s].fail, t[u].label)
				t[u].fail = f
				if t[f].id == 0 {
					f = t[f].suffix
				}
				t[u].suffix = f
			}
		}
	}
	for i, d := range files {
		stamp, remaining := uint16(i+1), len(ids)
		var s int32
		for _, c := range d {
			s = advanceBH(t, s, c)
			u := s
			if t[u].id == 0 {
				u = t[u].suffix
			}
			// A seen terminal has already emitted all its suffixes.
			for u != 0 && t[u].stamp != stamp {
				emitBH(out[i*stride:], p.same, t[u].id)
				t[u].stamp = stamp
				remaining--
				u = t[u].suffix
			}
			if remaining == 0 {
				break
			}
		}
	}
}
