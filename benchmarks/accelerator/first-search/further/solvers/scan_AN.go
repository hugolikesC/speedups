package main

import "bytes"

// One-based IDs reserve zero for the end of either chain.
type termAN struct {
	duplicate, next, offset uint16
	a, b                    byte
}

func emitAN(row []uint64, terms []termAN, id uint16) {
	for id != 0 {
		j := id - 1
		row[j>>6] |= uint64(1) << (j & 63)
		id = terms[id].duplicate
	}
}

// The first byte selects a shard. Only slots with this high bit are list
// heads, so unused scores need no clearing. Next links use the same tag.
const headAN uint16 = 1 << 15

type pairsAN [256]*[256]uint16

func (p *pairsAN) rowAN(a byte) *[256]uint16 {
	r := p[a]
	if r == nil {
		r = new([256]uint16)
		p[a] = r
	}
	return r
}

func (p *pairsAN) insertAN(id uint16, t *termAN) {
	slot := &p[t.a][t.b]
	t.next = *slot
	if t.next&headAN == 0 {
		t.next = 0
	}
	*slot = id | headAN
}

func (p *pairsAN) buildAN(files, words [][]byte, size int, ids []uint16, terms []termAN) {
	// Take eight adjacent samples per block, carrying the sample position
	// across files but never a byte pair. At most 3072 blocks contribute,
	// so even with 4096 anchor choices all scores stay below headAN.
	gap := max(8, ((size+3071)/3072)|1)
	pos := 0
	for _, text := range files {
		for pos+1 < len(text) {
			stop := min(pos+8, len(text)-1)
			for j := pos; j < stop; j++ {
				p.rowAN(text[j])[text[j+1]]++
			}
			pos += gap
		}
		pos = max(0, pos-len(text))
	}

	// A small score makes an anchor attractive. Increment the chosen
	// score to distribute terms that have many equally good alternatives.
	var active [256]bool
	for _, id := range ids {
		w := words[id-1]
		best, off := uint16(65535), 0
		for k := 1; k < len(w); k++ {
			freq := p[w[k-1]]
			if freq == nil || freq[w[k]] == 0 {
				off = k - 1
				break
			}
			if freq[w[k]] < best {
				best, off = freq[w[k]], k-1
			}
		}
		t := &terms[id]
		t.offset, t.a, t.b = uint16(off), w[off], w[off+1]
		p.rowAN(t.a)[t.b]++
		active[t.a] = true
	}
	// All irrelevant first bytes share a single read-only empty shard.
	var empty [256]uint16
	for a, used := range active {
		if !used {
			p[a] = &empty
		}
	}
	for _, id := range ids {
		p.insertAN(id, &terms[id])
	}
}

// Return false if this file warrants switching to the trie. In that case
// neither the pair lists nor their temporary removal chain are needed again.
func (p *pairsAN) walkAN(text []byte, words [][]byte, terms []termAN, left int, row []uint64) bool {
	work := 0
	var removed uint16
	for j := 0; j+1 < len(text) && left > 0; {
		// Four independent lookups share one branch on the usual miss.
		stop := len(text) - 1
		if stop-j >= 4 {
			v := text[j : j+5]
			tags := p[v[0]][v[1]] | p[v[1]][v[2]] | p[v[2]][v[3]] | p[v[3]][v[4]]
			if tags&headAN == 0 {
				j += 4
				continue
			}
			stop = j + 4
		}
		for ; j < stop; j++ {
			link := &p[text[j]][text[j+1]]
			for *link&headAN != 0 {
				id := *link &^ headAN
				t := &terms[id]
				w := words[id-1]
				start := j - int(t.offset)
				end := start + len(w)
				work++
				found := len(w) == 2
				if !found && start >= 0 && end <= len(text) && text[start] == w[0] && text[end-1] == w[len(w)-1] {
					work += len(w) >> 4
					found = bytes.Equal(text[start:end], w)
				}
				if work > 2*j+256 {
					return false
				}
				if found {
					emitAN(row, terms, id)
				} else if end <= len(text) {
					link = &t.next
					continue
				}
				// All later starts would also overrun, or we already matched.
				*link = t.next
				t.next, removed = removed, id
				left--
			}
		}
	}
	for removed != 0 {
		id := removed
		removed = terms[id].next
		p.insertAN(id, &terms[id])
	}
	return true
}

// Aho-Corasick fallback. Only branching nodes allocate a byte table.
// There are fewer of these than distinct words, even for very long terms.
type nodeAN struct {
	branch                    *[256]int32
	child, peer, fail, suffix int32
	id, seen                  uint16
	label                     byte
}

func (n *nodeAN) edgeAN(c byte, nodes []nodeAN) int32 {
	if n.branch != nil {
		return n.branch[c]
	}
	if u := n.child; u != 0 && nodes[u].label == c {
		return u
	}
	return 0
}

func followAN(nodes []nodeAN, s int32, c byte) int32 {
	for {
		next := nodes[s].edgeAN(c, nodes)
		if next != 0 || s == 0 {
			return next
		}
		s = nodes[s].fail
	}
}

func trieAN(words [][]byte, ids []uint16) []nodeAN {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	nodes := make([]nodeAN, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			next := nodes[s].edgeAN(c, nodes)
			if next == 0 {
				next = int32(len(nodes))
				old := nodes[s].child
				nodes = append(nodes, nodeAN{label: c, peer: old})
				if old != 0 {
					if nodes[s].branch == nil {
						nodes[s].branch = new([256]int32)
						nodes[s].branch[nodes[old].label] = old
					}
					nodes[s].branch[c] = next
				}
				nodes[s].child = next
			}
			s = next
		}
		nodes[s].id = id
	}
	// Process parents first so terminal suffix links are ready for children.
	queue := make([]int32, 1, len(nodes))
	for i := 0; i < len(queue); i++ {
		parent := queue[i]
		for u := nodes[parent].child; u != 0; u = nodes[u].peer {
			queue = append(queue, u)
			if parent == 0 {
				continue
			}
			f := followAN(nodes, nodes[parent].fail, nodes[u].label)
			nodes[u].fail = f
			if nodes[f].id == 0 {
				f = nodes[f].suffix
			}
			nodes[u].suffix = f
		}
	}
	return nodes
}

func replayAN(files, words [][]byte, ids []uint16, terms []termAN, out []uint64, stride int) {
	nodes := trieAN(words, ids)
	for i, text := range files {
		stamp := uint16(i + 1)
		left := len(ids)
		var state int32
		for _, c := range text {
			state = followAN(nodes, state, c)
			terminal := state
			if nodes[terminal].id == 0 {
				terminal = nodes[terminal].suffix
			}
			// An already emitted word implies its suffixes were emitted too.
			for terminal != 0 && nodes[terminal].seen != stamp {
				emitAN(out[i*stride:], terms, nodes[terminal].id)
				nodes[terminal].seen = stamp
				terminal = nodes[terminal].suffix
				left--
			}
			if left == 0 {
				break
			}
		}
	}
}

func scanAN(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	size, longest := 0, 0
	if len(words) > 12 {
		for _, f := range files {
			size += len(f)
			longest = max(longest, len(f))
		}
		if size == 0 {
			return out
		}
	}
	if len(words) <= 12 || size <= (256<<10)/len(words) {
		for i, f := range files {
			if len(f) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(f, w) {
					out[i*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}

	terms := make([]termAN, len(words)+1)
	ids := make([]uint16, 0, len(words))
	unique := make(map[string]uint16, len(words))
	var singles, seen [256]uint16
	one := 0
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if len(w) == 1 {
			if singles[w[0]] == 0 {
				one++
			}
			terms[id].duplicate, singles[w[0]] = singles[w[0]], id
		} else if first := unique[string(w)]; first != 0 {
			terms[id].duplicate, terms[first].duplicate = terms[first].duplicate, id
		} else {
			unique[string(w)] = id
			ids = append(ids, id)
		}
	}
	// A few individual byte searches avoid a scalar pass for a missing byte.
	if one > 0 && one <= 4 {
		for c, id := range singles {
			if id != 0 {
				for i, f := range files {
					if bytes.IndexByte(f, byte(c)) >= 0 {
						emitAN(out[i*stride:], terms, id)
					}
				}
			}
		}
	} else if one > 4 {
		for i, f := range files {
			stamp, left := uint16(i+1), one
			for _, c := range f {
				if id := singles[c]; id != 0 && seen[c] != stamp {
					emitAN(out[i*stride:], terms, id)
					seen[c] = stamp
					left--
					if left == 0 {
						break
					}
				}
			}
		}
	}
	if len(ids) <= 12 {
		for i, f := range files {
			for _, id := range ids {
				if bytes.Contains(f, words[id-1]) {
					emitAN(out[i*stride:], terms, id)
				}
			}
		}
		return out
	}
	var index pairsAN
	index.buildAN(files, words, size, ids, terms)
	for i, f := range files {
		if !index.walkAN(f, words, terms, len(ids), out[i*stride:(i+1)*stride]) {
			// Replay includes this document. OR preserves any earlier hits.
			replayAN(files[i:], words, ids, terms, out[i*stride:], stride)
			break
		}
	}
	return out
}
