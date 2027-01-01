package main

import (
	"bytes"
	"math/bits"
)

// A compact failure automaton for inputs with too many partial hits.
// One child is inline. Only forks need a byte table, so at most one
// 256-entry table per word is needed even with very long unary paths.
type stateCI struct {
	edge, fail, emit int32
	word, stamp      uint16
	letter           byte
}

func machineCI(words [][]byte, ids []int) func([]byte, []uint64, uint16) {
	size := 1
	for _, j := range ids {
		size += len(words[j])
	}
	nodes := make([]stateCI, 1, size)
	fork := make([]*[256]int32, 1, len(words)+1)
	next := make([]uint16, len(words))
	child := func(p int32, c byte) int32 {
		e := nodes[p].edge
		if e < 0 {
			return fork[-e][c]
		}
		if nodes[e].letter == c {
			return e
		}
		return 0
	}
	step := func(p int32, c byte) int32 {
		for {
			v := child(p, c)
			if v != 0 || p == 0 {
				return v
			}
			p = nodes[p].fail
		}
	}

	// Extend all live words one level at a time. Failure transitions
	// only consult shallower levels, which are already complete.
	active := append([]int(nil), ids...)
	state := make([]int32, len(words))
	for depth := 0; len(active) > 0; depth++ {
		keep := active[:0]
		for _, j := range active {
			p, c := state[j], words[j][depth]
			v := child(p, c)
			if v == 0 {
				v = int32(len(nodes))
				nodes = append(nodes, stateCI{letter: c})
				e := nodes[p].edge
				if e > 0 {
					table := new([256]int32)
					table[nodes[e].letter] = e
					e = -int32(len(fork))
					fork = append(fork, table)
					nodes[p].edge = e
				}
				if e < 0 {
					fork[-e][c] = v
				} else {
					nodes[p].edge = v
				}
				if p != 0 {
					f := step(nodes[p].fail, c)
					nodes[v].fail, nodes[v].emit = f, nodes[f].emit
				}
			}
			if depth+1 == len(words[j]) {
				next[j], nodes[v].word = nodes[v].word, uint16(j+1)
				nodes[v].emit = v
			} else {
				state[j] = v
				keep = append(keep, j)
			}
		}
		active = keep
	}
	return func(file []byte, row []uint64, stamp uint16) {
		p := int32(0)
		for _, c := range file {
			p = step(p, c)
			// After the first visit all terminal suffixes are set too.
			for v := nodes[p].emit; v != 0 && nodes[v].stamp != stamp; v = nodes[nodes[v].fail].emit {
				nodes[v].stamp = stamp
				for id := nodes[v].word; id != 0; id = next[id-1] {
					j := id - 1
					row[j>>6] |= 1 << (j & 63)
				}
			}
		}
	}
}

type anchorCI struct {
	key                uint32
	word, offset, next uint16
}

func gramCI(b []byte, width int) uint32 {
	if len(b) >= 4 {
		v := uint32(b[0]) | uint32(b[1])<<8 | uint32(b[2])<<16 | uint32(b[3])<<24
		return v & (^uint32(0) >> (32 - 8*width))
	}
	var v uint32
	for i, c := range b[:width] {
		v |= uint32(c) << (8 * i)
	}
	return v
}

// Probe every hop-th window. For each word, index hop consecutive
// windows so any alignment of a real occurrence necessarily hits one.
func searchCI(files, words [][]byte, ids []int, width, hop int, out []uint64) {
	stride := (len(words) + 63) / 64
	// At most 4096 words times 8 offsets. Zero is the list terminator.
	shift := 32 - min(16, max(9, bits.Len(uint(len(ids)*hop*16-1))))
	hash := func(k uint32) uint32 { return (k * 2654435761) >> shift }
	heads := make([]uint16, 1<<(32-shift))
	// A small sample guides anchor choice. Counts affect speed only.
	freq := make([]uint16, len(heads))
	if width == 4 {
		left := 8192
		for _, f := range files {
			end := max(0, min(len(f)-3, left))
			for i := range end {
				freq[hash(gramCI(f[i:], 4))]++
			}
			left -= end
			if left == 0 {
				break
			}
		}
	}
	entries := make([]anchorCI, 1, 1+len(ids)*hop)
	for _, j := range ids {
		w := words[j]
		offset, cost, best := 0, 0, 1<<30
		for i := 0; len(w) > hop+3 && i+4 <= len(w) && best != 0; i++ {
			cost += int(freq[hash(gramCI(w[i:], 4))])
			if i >= hop {
				cost -= int(freq[hash(gramCI(w[i-hop:], 4))])
			}
			if i+1 >= hop && cost < best {
				offset, best = i+1-hop, cost
			}
		}
		for i := offset; i < offset+hop; i++ {
			k := gramCI(w[i:], width)
			h := hash(k)
			entries = append(entries, anchorCI{k, uint16(j), uint16(i), heads[h]})
			heads[h] = uint16(len(entries) - 1)
			freq[h]++
		}
	}
	var fallback func([]byte, []uint64, uint16)
	removed := make([]uint16, 0, len(entries))
	for i, f := range files {
		row := out[i*stride : (i+1)*stride]
		budget, left := 64+len(f)/4, len(ids)
	scan:
		for pos := hop - 1; pos <= len(f)-width; pos += hop {
			k := gramCI(f[pos:], width)
			link := &heads[hash(k)]
			for *link != 0 {
				e := &entries[*link]
				j := e.word
				bit := uint64(1) << (j & 63)
				if row[j>>6]&bit == 0 {
					p, w := pos-int(e.offset), words[j]
					if e.key != k || p < 0 || p+len(w) > len(f) || (len(w) != width && !bytes.Equal(f[p:p+len(w)], w)) {
						// Bound speculative work even on repeated near matches.
						budget -= 1 + len(w)/128
						if budget < 0 {
							if fallback == nil {
								fallback = machineCI(words, ids)
							}
							fallback(f, row, uint16(i+1))
							break scan
						}
						link = &e.next
						continue
					}
					row[j>>6] |= bit
					left--
					if left == 0 {
						break scan
					}
				}
				// Unlink hits for this document only. Other alignments
				// of the same word are removed lazily when encountered.
				removed = append(removed, *link)
				*link = e.next
			}
		}
		for _, u := range removed {
			e := &entries[u]
			h := hash(e.key)
			e.next, heads[h] = heads[h], u
		}
		removed = removed[:0]
	}
}

func matchCI(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	for _, f := range files {
		total += len(f)
		longest = max(longest, len(f))
	}
	if longest == 0 {
		return out
	}
	var count [5]int
	for _, w := range words {
		if len(w) <= longest {
			count[min(4, len(w))]++
		}
	}
	var groups [5][]int
	hop := 8
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		q := min(4, len(w))
		if count[q] <= 10 || total+32*len(files) < 2048+131072/count[q] {
			for i, f := range files {
				if bytes.Contains(f, w) {
					out[i*stride+j/64] |= 1 << (j & 63)
				}
			}
			continue
		}
		groups[q] = append(groups[q], j)
		if q == 4 {
			hop = min(hop, len(w)-3)
		}
	}
	// Extra alignments only pay for themselves on enough document bytes.
	for hop > 1 && total < 8*hop*(hop-1)*len(groups[4]) {
		hop--
	}
	for q := 4; q >= 1; q-- {
		if len(groups[q]) != 0 {
			searchCI(files, words, groups[q], q, hop, out)
		}
		hop = 1
	}
	return out
}
