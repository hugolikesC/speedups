package main

import "bytes"

// Pick one anchor per residue modulo step. For every match starting at s,
// the anchor with offset congruent to -s lands on a scanned position.
// Tags hold all two to four window bytes. The hash only selects a bucket.
type anchorR struct {
	tag              uint32
	id, offset, next uint16
}

type indexR struct {
	head        *[1 << 16]uint16
	links       []anchorR
	words       [][]byte
	same        []uint16
	width, step int
	mask        uint32
	left, work  int
	removed     uint16
}

func hashR(v uint32) uint16 { return uint16(v ^ ((v >> 16) * 0x9e37)) }

func fourR(b []byte) uint32 {
	_ = b[3]
	return uint32(b[0]) | uint32(b[1])<<8 | uint32(b[2])<<16 | uint32(b[3])<<24
}

func readR(b []byte, width int) uint32 {
	if width == 4 {
		return fourR(b)
	}
	v := uint32(b[0]) | uint32(b[1])<<8
	if width == 3 {
		v |= uint32(b[2]) << 16
	}
	return v
}

// Fewer than 16K evenly spaced samples plus one per document and
// at most four increments per word fit in uint16.
func buildR(files, words [][]byte, ids, same []uint16, total, shortest int) *indexR {
	width := min(4, shortest)
	if shortest == 4 {
		width = 3
	}
	step := shortest - width + 1
	p := &indexR{
		head: new([1 << 16]uint16), links: make([]anchorR, 1, 1+len(ids)*step),
		words: words, same: same, width: width, step: step,
		mask: ^uint32(0) >> (8 * (4 - width)),
	}
	score := new([1 << 16]uint16)
	gap := 1 + total/16384
	for _, d := range files {
		for i := 0; i+width <= len(d); i += gap {
			score[hashR(readR(d[i:], width))]++
		}
	}
	for _, id := range ids {
		w := words[id-1]
		for r := 0; r < step; r++ {
			pos, cost := r, ^uint16(0)
			for i := r; cost != 0 && i+width <= len(w); i += step {
				n := score[hashR(readR(w[i:], width))]
				if n < cost {
					pos, cost = i, n
				}
			}
			tag := readR(w[pos:], width)
			k := hashR(tag)
			score[k]++
			p.links = append(p.links, anchorR{tag, id, uint16(pos), p.head[k]})
			p.head[k] = uint16(len(p.links) - 1)
		}
	}
	return p
}

// The first copy of a word holds a one-based list of its other output bits.
func markR(row []uint64, same []uint16, id uint16) {
	for ; id != 0; id = same[id] {
		j := id - 1
		row[j>>6] |= 1 << (j & 63)
	}
}

// Remove a link on success. Other offsets for the same word retire lazily.
// Charge failed probes and long comparisons to bound work on repetitive data.
func (p *indexR) probeR(d []byte, row []uint64, i int, tag uint32, k uint16) bool {
	link := &p.head[k]
	for *link != 0 {
		idx := *link
		a := &p.links[idx]
		j := a.id - 1
		if row[j>>6]&(1<<(j&63)) == 0 {
			p.work++
			if p.work > i+512 {
				return false
			}
			w := p.words[j]
			start := i - int(a.offset)
			end := start + len(w)
			if a.tag != tag || start < 0 || end > len(d) ||
				d[start] != w[0] || d[end-1] != w[len(w)-1] {
				link = &a.next
				continue
			}
			p.work += len(w) >> 4
			if !bytes.Equal(d[start:end], w) {
				link = &a.next
				continue
			}
			markR(row, p.same, a.id)
			p.left--
		}
		*link = a.next
		a.next, p.removed = p.removed, idx
	}
	return true
}

func (p *indexR) searchR(d []byte, row []uint64, count int) bool {
	p.left, p.work = count, 0
	step, mask, head := p.step, p.mask, p.head
	i := 0
	// The common path has four independent loads and one empty-bucket test.
	for ; i+3*step+4 <= len(d) && p.left != 0; i += 4 * step {
		b := d[i:]
		t0, t1 := fourR(b)&mask, fourR(b[step:])&mask
		t2, t3 := fourR(b[2*step:])&mask, fourR(b[3*step:])&mask
		k0, k1, k2, k3 := hashR(t0), hashR(t1), hashR(t2), hashR(t3)
		if head[k0]|head[k1]|head[k2]|head[k3] == 0 {
			continue
		}
		if head[k0] != 0 && !p.probeR(d, row, i, t0, k0) ||
			head[k1] != 0 && !p.probeR(d, row, i+step, t1, k1) ||
			head[k2] != 0 && !p.probeR(d, row, i+2*step, t2, k2) ||
			head[k3] != 0 && !p.probeR(d, row, i+3*step, t3, k3) {
			return false
		}
	}
	for ; i+p.width <= len(d) && p.left != 0; i += step {
		tag := readR(d[i:], p.width)
		k := hashR(tag)
		if head[k] != 0 && !p.probeR(d, row, i, tag, k) {
			return false
		}
	}
	for p.removed != 0 {
		idx := p.removed
		a := &p.links[idx]
		k := hashR(a.tag)
		p.removed, a.next, head[k] = a.next, head[k], idx
	}
	return true
}

// Aho-Corasick fallback, adapted from the pair search. At most 4095
// branching nodes have a full child table. All other nodes use one edge.
type stateR struct {
	edges                        *[256]int32
	child, sibling, fail, suffix int32
	id, stamp                    uint16
	label                        byte
}

func childR(t []stateR, s int32, c byte) int32 {
	if tab := t[s].edges; tab != nil {
		return tab[c]
	}
	if u := t[s].child; u != 0 && t[u].label == c {
		return u
	}
	return 0
}

func advanceR(t []stateR, s int32, c byte) int32 {
	for {
		next := childR(t, s, c)
		if next != 0 || s == 0 {
			return next
		}
		s = t[s].fail
	}
}

func replayR(files, words [][]byte, ids, same []uint16, out []uint64, stride int) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := make([]stateR, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := childR(t, s, c)
			if u == 0 {
				u = int32(len(t))
				old := t[s].child
				t = append(t, stateR{label: c, sibling: old})
				if old != 0 {
					if t[s].edges == nil {
						t[s].edges = new([256]int32)
						t[s].edges[t[old].label] = old
					}
					t[s].edges[c] = u
				}
				t[s].child = u
			}
			s = u
		}
		t[s].id = id
	}

	queue := make([]int32, 1, len(t))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := t[s].child; u != 0; u = t[u].sibling {
			queue = append(queue, u)
			if s == 0 {
				continue
			}
			f := advanceR(t, t[s].fail, t[u].label)
			t[u].fail = f
			if t[f].id == 0 {
				f = t[f].suffix
			}
			t[u].suffix = f
		}
	}
	for i, d := range files {
		row, stamp, left := out[i*stride:(i+1)*stride], uint16(i+1), len(ids)
		var s int32
		for _, c := range d {
			s = advanceR(t, s, c)
			u := s
			if t[u].id == 0 {
				u = t[u].suffix
			}
			// A visited terminal already reported all its suffixes here.
			for u != 0 && t[u].stamp != stamp {
				markR(row, same, t[u].id)
				t[u].stamp = stamp
				left--
				u = t[u].suffix
			}
			if left == 0 {
				break
			}
		}
	}
}

func scanR(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	if len(words) > 12 {
		for _, d := range files {
			total, longest = total+len(d), max(longest, len(d))
		}
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for i, d := range files {
			if len(d) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(d, w) {
					out[i*stride+j/64] |= 1 << (j & 63)
				}
			}
		}
		return out
	}

	known := make(map[string]uint16, len(words))
	same := make([]uint16, len(words)+1)
	ids := make([]uint16, 0, len(words))
	var counts [8]int
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if prev := known[string(w)]; prev != 0 {
			same[id], same[prev] = same[prev], id
			continue
		}
		known[string(w)] = id
		counts[min(7, len(w))]++
		ids = append(ids, id)
	}

	// Up to three unusually short searches can run separately so that
	// the shortest outlier need not set the stride for the entire batch.
	shortest, spare := 2, 3
	for shortest < 7 && counts[shortest] <= spare {
		spare -= counts[shortest]
		shortest++
	}
	many := len(ids)-counts[1] > 12
	var singles, seen [256]uint16
	long := ids[:0]
	for _, id := range ids {
		w := words[id-1]
		switch {
		case many && len(w) >= shortest:
			long = append(long, id)
		case len(w) == 1 && counts[1] > 6:
			singles[w[0]] = id
		default:
			for i, d := range files {
				if bytes.Contains(d, w) {
					markR(out[i*stride:], same, id)
				}
			}
		}
	}
	if counts[1] > 6 {
		for i, d := range files {
			left, stamp := counts[1], uint16(i+1)
			for _, c := range d {
				if id := singles[c]; id != 0 && seen[c] != stamp {
					markR(out[i*stride:], same, id)
					seen[c], left = stamp, left-1
					if left == 0 {
						break
					}
				}
			}
		}
	}
	if len(long) == 0 {
		return out
	}
	plan := buildR(files, words, long, same, total, shortest)
	for i, d := range files {
		if len(d) >= shortest && !plan.searchR(d, out[i*stride:(i+1)*stride], len(long)) {
			// Replaying the partial row is safe since output only gains bits.
			replayR(files[i:], words, long, same, out[i*stride:], stride)
			break
		}
	}
	return out
}
