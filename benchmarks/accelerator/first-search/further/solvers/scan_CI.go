package main

import "bytes"

// References are one-based. Duplicate outputs and anchor chains are
// independent so removing a hit never loses its other bit positions.
type termCI struct {
	same, next, key, offset uint16
	stamp, misses           uint16
}

func markCI(row []uint64, terms []termCI, id uint16) {
	for ; id != 0; id = terms[id].same {
		j := id - 1
		row[j>>6] |= 1 << (j & 63)
	}
}

// If a proposed period holds throughout, each word present has a start
// in the first period. Otherwise the sample only tunes the block size.
func blocksCI(data []byte, width int) ([]byte, int) {
	if len(data) >= 4096 {
		if period := bytes.Index(data[1:129], data[:16]) + 1; period != 0 {
			if bytes.Equal(data[period:], data[:len(data)-period]) {
				return data[:period+width-1], 480
			}
			return data, 512 / period * period
		}
	}
	return data, 480
}

// Every candidate anchored here has an identical predecessor one block
// earlier, including the entire surrounding word. The trailing context
// also shows that the trie state at the end equals the state at the start.
func repeatCI(data []byte, start, block, width int) bool {
	return start >= width+block && start+block+width <= len(data) &&
		bytes.Equal(data[start-width-block:start+width], data[start-width:start+block+width])
}

func pairCI(a, b byte) uint16 { return uint16(a)<<8 | uint16(b) }

func anchorsCI(files, words [][]byte, ids []uint16, terms []termCI, total int) []uint16 {
	// Reuse the sample counts as heads. At most 32768 samples plus one
	// per file and one vote per representative fit in each counter.
	table := make([]uint16, 1<<16)
	step := 1 + total/32768
	for i, d := range files {
		for j := 1 + i%step; j < len(d); j += step {
			table[pairCI(d[j-1], d[j])]++
		}
	}
	for _, id := range ids {
		w := words[id-1]
		key, pos := pairCI(w[0], w[1]), 1
		for j := 2; j < len(w); j++ {
			k := pairCI(w[j-1], w[j])
			if table[k] < table[key] {
				key, pos = k, j
			}
		}
		table[key]++
		terms[id].key, terms[id].offset = key, uint16(pos)
	}
	clear(table)
	for _, id := range ids {
		e := &terms[id]
		e.next, table[e.key] = table[e.key], id
	}
	return table
}

func scanCI(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	if len(words) > 12 {
		for _, d := range files {
			total += len(d)
			longest = max(longest, len(d))
		}
	}
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for i, d := range files {
			if len(d) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(d, w) {
					out[i*stride+j/64] |= 1 << uint(j&63)
				}
			}
		}
		return out
	}

	terms := make([]termCI, len(words)+1)
	ids := make([]uint16, 0, len(words))
	singles := make([]uint16, 0, 8)
	known := make(map[string]uint16, len(words))
	width := 0
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := known[string(w)]; first != 0 {
			terms[id].same, terms[first].same = terms[first].same, id
			continue
		}
		known[string(w)] = id
		if len(w) == 1 {
			singles = append(singles, id)
		} else {
			ids = append(ids, id)
			width = max(width, len(w))
		}
	}

	// For a handful of single bytes, use direct searches to avoid
	// a full pass through a mostly empty lookup table.
	if len(singles) > 8 {
		var single, seen [256]uint16
		for _, id := range singles {
			single[words[id-1][0]] = id
		}
		for i, d := range files {
			left, stamp := len(singles), uint16(i+1)
			for _, c := range d {
				if id := single[c]; id != 0 && seen[c] != stamp {
					markCI(out[i*stride:], terms, id)
					seen[c] = stamp
					left--
					if left == 0 {
						break
					}
				}
			}
		}
		singles = nil
	}
	if len(ids) <= 12 {
		singles = append(singles, ids...)
		ids = nil
	}
	if len(singles) > 0 {
		for i, d := range files {
			for _, id := range singles {
				if bytes.Contains(d, words[id-1]) {
					markCI(out[i*stride:], terms, id)
				}
			}
		}
	}
	if len(ids) == 0 {
		return out
	}

	head := anchorsCI(files, words, ids, terms, total)
	var machine trieCI
	for i, d := range files {
		row := out[i*stride : (i+1)*stride]
		stamp := uint16(i + 1)
		left, work, direct := len(ids), 0, 4
		var removed uint16
		d, block := blocksCI(d, width)
	blocks:
		for start := 1; start < len(d); start += block {
			if repeatCI(d, start, block, width) {
				continue
			}
			end := min(start+block, len(d))
			for j := start; j < end; j++ {
				key := pairCI(d[j-1], d[j])
				if head[key] == 0 {
					continue
				}
				link := &head[key]
				for *link != 0 {
					id := *link
					e := &terms[id]
					w := words[id-1]
					a := j - int(e.offset)
					b := a + len(w)
					hit := len(w) == 2
					cost := 1
					if !hit && a >= 0 && b <= len(d) && d[a] == w[0] && d[b-1] == w[len(w)-1] {
						hit = bytes.Equal(d[a:b], w)
						cost += len(w) >> 4
					}
					if !hit {
						// Charge only failures. A noisy document can trigger
						// replay without forcing it on all subsequent files.
						work += cost
						if work > j+256 {
							if machine == nil {
								machine = newTrieCI(words, ids)
							}
							machine.replayCI(d, terms, row, stamp, len(ids), block, width)
							break blocks
						}
						if direct == 0 || !e.noisyCI(stamp, cost) {
							link = &e.next
							continue
						}
						direct--
						hit = bytes.Contains(d[max(0, a+1):], w)
					}
					if hit {
						markCI(row, terms, id)
					}
					left--
					*link = e.next
					e.next, removed = removed, id
				}
				if left == 0 {
					break blocks
				}
				// At most four unmarked representatives remain, including
				// any direct misses. All anchors through j have been tested.
				if left <= direct && len(d)-j > 2048+8*len(ids) {
					for _, id := range ids {
						bit := id - 1
						if row[bit>>6]&(1<<(bit&63)) == 0 {
							pos := max(0, j+1-int(terms[id].offset))
							if bytes.Contains(d[pos:], words[bit]) {
								markCI(row, terms, id)
							}
						}
					}
					break blocks
				}
			}
		}
		// Restore every retired term, including direct misses.
		for removed != 0 {
			e := &terms[removed]
			removed, e.next, head[e.key] = e.next, head[e.key], removed
		}
	}
	return out
}

// For a few expensive anchors, finish the word with a direct search.
// Per-document tags avoid clearing the dictionary between scans.
func (e *termCI) noisyCI(stamp uint16, cost int) bool {
	if e.stamp != stamp {
		e.stamp, e.misses = stamp, 0
	}
	e.misses += uint16(min(3, cost))
	return e.misses >= 12
}

// Sparse Aho-Corasick replay. At most 4095 branching states need full
// tables. Other states keep just the first edge and a sibling link.
type stateCI struct {
	table                        *[256]int32
	child, sibling, fail, output int32
	word, seen                   uint16
	label                        byte
}

type trieCI []stateCI

func (t trieCI) stepCI(s int32, c byte, follow bool) int32 {
	for {
		u := t[s].child
		if tab := t[s].table; tab != nil {
			u = tab[c]
		} else if t[u].label != c {
			u = 0
		}
		if u != 0 || s == 0 || !follow {
			return u
		}
		s = t[s].fail
	}
}

func newTrieCI(words [][]byte, ids []uint16) trieCI {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := make(trieCI, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := t.stepCI(s, c, false)
			if u == 0 {
				u = int32(len(t))
				prev := t[s].child
				t = append(t, stateCI{label: c, sibling: prev})
				if prev != 0 {
					if t[s].table == nil {
						t[s].table = new([256]int32)
						t[s].table[t[prev].label] = prev
					}
					t[s].table[c] = u
				}
				t[s].child = u
			}
			s = u
		}
		t[s].word = id
	}
	queue := make([]int32, 1, len(t))
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for u := t[s].child; u != 0; u = t[u].sibling {
			queue = append(queue, u)
			if s != 0 {
				t[u].fail = t.stepCI(t[s].fail, t[u].label, true)
			}
			t[u].output = t[t[u].fail].output
			if t[u].word != 0 {
				t[u].output = u
			}
		}
	}
	return t
}

func (t trieCI) replayCI(d []byte, terms []termCI, row []uint64, stamp uint16, left, block, width int) {
	var s int32
	for j := 0; j < len(d); j += block {
		if repeatCI(d, j, block, width) {
			continue
		}
		for _, c := range d[j:min(j+block, len(d))] {
			s = t.stepCI(s, c, true)
			// Visiting a terminal also covers all its terminal suffixes.
			for u := t[s].output; u != 0 && t[u].seen != stamp; u = t[t[u].fail].output {
				markCI(row, terms, t[u].word)
				t[u].seen = stamp
				left--
			}
			if left == 0 {
				return
			}
		}
	}
}
