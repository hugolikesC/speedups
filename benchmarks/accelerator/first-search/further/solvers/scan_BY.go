package main

import "bytes"

// One representative per distinct literal. Word numbers start at one.
type literalBY struct {
	text            []byte
	duplicate, seen uint16
}

type batchBY struct {
	files         [][]byte
	terms         []literalBY
	out           []uint64
	stride, total int
}

func (b *batchBY) emitBY(row []uint64, id uint16) {
	for ; id != 0; id = b.terms[id].duplicate {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
	}
}

func (b *batchBY) directBY(ids []uint16) {
	if len(ids) == 0 {
		return
	}
	for i, d := range b.files {
		for _, id := range ids {
			if bytes.Contains(d, b.terms[id].text) {
				b.emitBY(b.out[i*b.stride:], id)
			}
		}
	}
}

func (b *batchBY) singlesBY(ids []uint16) {
	if len(ids) <= 4 {
		b.directBY(ids)
		return
	}
	var lookup [256]uint16
	for _, id := range ids {
		lookup[b.terms[id].text[0]] = id
	}
	for i, d := range b.files {
		stamp, left := uint16(i+1), len(ids)
		for _, c := range d {
			if id := lookup[c]; id != 0 && b.terms[id].seen != stamp {
				b.emitBY(b.out[i*b.stride:], id)
				b.terms[id].seen = stamp
				left--
				if left == 0 {
					break
				}
			}
		}
	}
}

// Two-byte keys are exact. Longer blocks share a compact table and
// require a full literal comparison, including the selected block.
func blockBY(d []byte, width int, shift uint) uint16 {
	if width == 2 {
		return uint16(d[0]) | uint16(d[1])<<8
	}
	var x uint32
	if width == 4 {
		_ = d[3]
		x = uint32(d[0]) | uint32(d[1])<<8 | uint32(d[2])<<16 | uint32(d[3])<<24
	} else {
		x = uint32(d[0]) | uint32(d[1])<<8 | uint32(d[2])<<16
	}
	return uint16((x * 0x9e3779b1) >> (shift & 31))
}

type anchorBY struct{ id, offset, key, next uint16 }

// Scan only every hop-th position. Each word supplies one block at
// every offset modulo hop, so exactly one of its blocks is aligned at
// any possible start. Pick a rare block independently in each class.
func (b *batchBY) groupBY(ids []uint16) {
	if len(ids) <= 10 {
		b.directBY(ids)
		return
	}
	shortest := len(b.terms[ids[0]].text)
	for _, id := range ids {
		shortest = min(shortest, len(b.terms[id].text))
	}
	width := 4
	if shortest <= 3 {
		width = 2
	} else if shortest == 4 {
		width = 3
	}
	positions := shortest - width + 1
	hop := min(12, (positions+2)/2, 16384/len(ids))
	size, shift := 4096, uint(20)
	for size < 65536 && (width == 2 || size < 16*hop*len(ids)) {
		size *= 2
		shift--
	}
	head := make([]uint16, size)
	// Reuse the temporary frequency table for the final bucket heads.
	pace := max(17, (b.total>>13)|1)
	for _, d := range b.files {
		if len(d) < shortest {
			continue
		}
		for i := 0; i <= len(d)-width; i += pace {
			head[blockBY(d[i:], width, shift)]++
		}
	}
	anchors := make([]anchorBY, 1, 1+hop*len(ids))
	for _, id := range ids {
		w := b.terms[id].text
		for phase := 0; phase < hop; phase++ {
			off := len(w) - width - phase
			key := blockBY(w[off:], width, shift)
			for j := off - hop; j >= 0 && head[key] != 0; j -= hop {
				k := blockBY(w[j:], width, shift)
				if head[k] < head[key] {
					key, off = k, j
				}
			}
			head[key]++
			anchors = append(anchors, anchorBY{id: id, offset: uint16(off), key: key})
		}
	}
	clear(head)
	for i := 1; i < len(anchors); i++ {
		a := &anchors[i]
		a.next, head[a.key] = head[a.key], uint16(i)
	}
	for i, d := range b.files {
		if len(d) < shortest {
			continue
		}
		row := b.out[i*b.stride : (i+1)*b.stride]
		stamp, left := uint16(i+1), len(ids)
		budget := len(d) + 256
		var removed uint16
		for pos := 0; pos <= len(d)-width; pos += hop {
			key := blockBY(d[pos:], width, shift)
			if head[key] == 0 {
				continue
			}
			link := &head[key]
			for *link != 0 {
				idx := *link
				a := &anchors[idx]
				p := &b.terms[a.id]
				budget--
				if budget < 0 {
					b.replayBY(i, ids)
					return
				}
				if p.seen != stamp {
					w := p.text
					start := pos - int(a.offset)
					end := start + len(w)
					if end <= len(d) && len(w) <= len(d) {
						hit := len(w) == 2
						if !hit && start >= 0 && d[start] == w[0] && d[end-1] == w[len(w)-1] {
							budget -= len(w) >> 4
							hit = bytes.Equal(d[start:end], w)
						}
						if !hit {
							link = &a.next
							continue
						}
						b.emitBY(row, a.id)
						p.seen = stamp
						left--
					}
				}
				// This anchor hit, its sibling hit, or its last start passed.
				*link = a.next
				a.next, removed = removed, idx
			}
			if left == 0 {
				break
			}
		}
		for removed != 0 {
			a := &anchors[removed]
			removed, a.next, head[a.key] = a.next, head[a.key], removed
		}
	}
}

// Repetitive inputs can make every anchor a candidate. Switch the group
// to a suffix-linked trie once, replaying the current row by bitwise OR.
// At most one fewer node than the number of leaves needs a dense table.
type vertexBY struct {
	branch                    *[256]int32
	first, peer, fail, suffix int32
	term, reported            uint16
	label                     byte
}

func childBY(t []vertexBY, s int32, c byte) int32 {
	if tbl := t[s].branch; tbl != nil {
		return tbl[c]
	}
	if v := t[s].first; v != 0 && t[v].label == c {
		return v
	}
	return 0
}

func advanceBY(t []vertexBY, s int32, c byte) int32 {
	for {
		v := childBY(t, s, c)
		if v != 0 || s == 0 {
			return v
		}
		s = t[s].fail
	}
}

func (b *batchBY) replayBY(first int, ids []uint16) {
	size := 1
	for _, id := range ids {
		size += len(b.terms[id].text)
	}
	t := make([]vertexBY, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range b.terms[id].text {
			v := childBY(t, s, c)
			if v == 0 {
				v = int32(len(t))
				old := t[s].first
				t = append(t, vertexBY{peer: old, label: c})
				if old != 0 {
					if t[s].branch == nil {
						t[s].branch = new([256]int32)
						t[s].branch[t[old].label] = old
					}
					t[s].branch[c] = v
				}
				t[s].first = v
			}
			s = v
		}
		t[s].term = id
	}
	queue := make([]int32, 1, len(t))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for v := t[s].first; v != 0; v = t[v].peer {
			queue = append(queue, v)
			if s != 0 {
				f := advanceBY(t, t[s].fail, t[v].label)
				t[v].fail = f
				if t[f].term == 0 {
					f = t[f].suffix
				}
				t[v].suffix = f
			}
		}
	}
	for i := first; i < len(b.files); i++ {
		stamp, left := uint16(i+1), len(ids)
		var s int32
		for _, c := range b.files[i] {
			s = advanceBY(t, s, c)
			v := s
			if t[v].term == 0 {
				v = t[v].suffix
			}
			for v != 0 && t[v].reported != stamp {
				b.emitBY(b.out[i*b.stride:], t[v].term)
				t[v].reported = stamp
				left--
				v = t[v].suffix
			}
			if left == 0 {
				break
			}
		}
	}
}

func scanBY(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	longest, total := 0, 0
	for _, d := range files {
		longest = max(longest, len(d))
		total += len(d)
	}
	if longest == 0 {
		return out
	}
	if len(words) <= 12 || total <= 196608/len(words) {
		for i, d := range files {
			if len(d) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(d, w) {
					out[i*stride+j/64] |= uint64(1) << uint(j&63)
				}
			}
		}
		return out
	}
	b := batchBY{files, make([]literalBY, len(words)+1), out, stride, total}
	known := make(map[string]uint16, len(words))
	var singles, short, long []uint16
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := known[string(w)]; first != 0 {
			b.terms[id].duplicate, b.terms[first].duplicate = b.terms[first].duplicate, id
			continue
		}
		known[string(w)] = id
		b.terms[id].text = w
		switch {
		case len(w) == 1:
			singles = append(singles, id)
		case len(w) < 5:
			short = append(short, id)
		default:
			long = append(long, id)
		}
	}
	b.singlesBY(singles)
	// Separate a few short literals, or a substantial long vocabulary.
	// Otherwise keep both in one scan to avoid another pass over the text.
	if len(short) <= 2 || len(long) >= 192 {
		b.groupBY(short)
		b.groupBY(long)
	} else {
		b.groupBY(append(short, long...))
	}
	return out
}
