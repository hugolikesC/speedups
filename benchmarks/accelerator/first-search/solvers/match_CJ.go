package main

import (
	"bytes"
	"math/bits"
)

// A sparse Aho-Corasick machine is built only if candidate checks get
// expensive. Zero is the root. Word IDs and document stamps start at one.
// Each word byte needs at most a 32-byte node and a queue entry.
type nodeCJ struct {
	dense                        *[256]int32
	child, sibling, fail, suffix int32
	term, stamp                  uint16
	label                        byte
}

type trieCJ struct {
	nodes []nodeCJ
	same  []uint16
}

func (t *trieCJ) stepCJ(p int32, b byte, build bool) int32 {
	for {
		if row := t.nodes[p].dense; row != nil {
			if v := row[b]; v != 0 || p == 0 {
				return v
			}
		} else {
			for v := t.nodes[p].child; v != 0; v = t.nodes[v].sibling {
				if t.nodes[v].label == b {
					return v
				}
			}
		}
		if build {
			v := int32(len(t.nodes))
			t.nodes = append(t.nodes, nodeCJ{sibling: t.nodes[p].child, label: b})
			t.nodes[p].child = v
			return v
		}
		p = t.nodes[p].fail
	}
}

func buildCJ(words [][]byte, ids []int, size int) *trieCJ {
	t := &trieCJ{nodes: make([]nodeCJ, 1, size), same: make([]uint16, len(words))}
	for _, j := range ids {
		var p int32
		for _, b := range words[j] {
			p = t.stepCJ(p, b, true)
		}
		t.same[j], t.nodes[p].term = t.nodes[p].term, uint16(j+1)
	}
	queue := make([]int32, 1, len(t.nodes))
	for i := 0; i < len(queue); i++ {
		p, start := queue[i], len(queue)
		for v := t.nodes[p].child; v != 0; v = t.nodes[v].sibling {
			queue = append(queue, v)
			if p != 0 {
				n := &t.nodes[v]
				f := t.stepCJ(t.nodes[p].fail, n.label, false)
				n.fail = f
				if t.nodes[f].term == 0 {
					f = t.nodes[f].suffix
				}
				n.suffix = f
			}
		}
		// Each dense row beyond the root accounts for at least 16 edges.
		if p == 0 || len(queue)-start >= 16 {
			row := new([256]int32)
			for _, v := range queue[start:] {
				row[t.nodes[v].label] = v
			}
			t.nodes[p].dense = row
		}
	}
	return t
}

func (t *trieCJ) scanCJ(doc []byte, row []uint64, stamp uint16, left int) {
	var p int32
	for _, b := range doc {
		p = t.stepCJ(p, b, false)
		// Every previously visited state has already reported its suffixes.
		for v := p; v != 0 && t.nodes[v].stamp != stamp; v = t.nodes[v].suffix {
			t.nodes[v].stamp = stamp
			for id := t.nodes[v].term; id != 0; id = t.same[id-1] {
				j := id - 1
				row[j>>6] |= 1 << (j & 63)
				left--
				if left == 0 {
					return
				}
			}
		}
	}
}

type bucketCJ struct{ head, back, done uint16 }

func keyCJ(p []byte, shift uint) uint32 {
	_ = p[2]
	x := uint32(p[0]) | uint32(p[1])<<8 | uint32(p[2])<<16
	return (x * 0x9e3779b1) >> shift
}

// Align a common-width window at each word's end. The last three bytes
// select candidates. Earlier triples set the shortest safe advance after
// this probe. Hash collisions only shorten advances or add exact checks.
func skipCJ(files, words [][]byte, ids []int, out []uint64, stride int) {
	width, capacity := 64, 1
	for _, j := range ids {
		width = min(width, len(words[j]))
		capacity += len(words[j])
	}
	step := width - 2
	power := min(16, max(10, bits.Len(uint(4*step*len(ids)))))
	shift, table := uint(32-power), make([]bucketCJ, 1<<power)
	link := make([]uint16, len(words))
	for _, j := range ids {
		w := words[j][len(words[j])-width:]
		for k := 0; k < step-1; k++ {
			b := &table[keyCJ(w[k:], shift)]
			b.back = max(b.back, uint16(k+1))
		}
		b := &table[keyCJ(w[width-3:], shift)]
		link[j], b.head = b.head, uint16(j+1)
	}
	var fallback *trieCJ
	for f, doc := range files {
		stamp := uint16(f + 1)
		row := out[f*stride : (f+1)*stride]
		// Bound the work spent walking chains and comparing candidate bytes.
		left, budget := len(ids), len(doc)+128
		for end := width; end <= len(doc); end += step {
			b := &table[keyCJ(doc[end-3:], shift)]
			if b.head != 0 && b.done != stamp {
				b.done = stamp
				for id := b.head; id != 0; id = link[id-1] {
					j := id - 1
					flag := uint64(1) << (j & 63)
					w := words[j]
					budget -= 4
					if row[j>>6]&flag != 0 || len(w) > len(doc) {
						continue
					}
					start := end - len(w)
					if start >= 0 && doc[start] == w[0] {
						budget -= len(w)
						if bytes.Equal(doc[start:end], w) {
							row[j>>6] |= flag
							left--
							continue
						}
					}
					b.done = 0
				}
				if left == 0 || end == len(doc) {
					break
				}
				if budget < 0 && b.done != stamp {
					// Restart only this file. Presence bits are idempotent.
					if fallback == nil {
						fallback = buildCJ(words, ids, capacity)
					}
					fallback.scanCJ(doc, row, stamp, len(ids))
					break
				}
			}
			if step > 1 {
				end -= int(b.back)
			}
		}
	}
}

// Stamps avoid clearing the exact byte and pair tables for each file.
func shortCJ(files, words [][]byte, ids []int, out []uint64, stride int) {
	keys, size := make([]int, len(ids)), 256
	for i, j := range ids {
		w := words[j]
		keys[i] = int(w[0])
		if len(w) == 2 {
			size = 256 + (1 << 16)
			keys[i] = 256 + (int(w[0]) << 8) + int(w[1])
		}
	}
	seen := make([]uint16, size)
	for f, doc := range files {
		tag := uint16(f + 1)
		// A short prefix often contains every requested character.
		for i, limit := 0, min(len(doc), 2048); i < len(doc); limit = len(doc) {
			for ; i < limit; i++ {
				seen[doc[i]] = tag
				if i != 0 && size > 256 {
					seen[256+(int(doc[i-1])<<8)+int(doc[i])] = tag
				}
			}
			all := true
			for k, j := range ids {
				if seen[keys[k]] == tag {
					out[f*stride+j/64] |= 1 << (j & 63)
				} else {
					all = false
				}
			}
			if all {
				break
			}
		}
	}
}

func matchCJ(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	if len(words) <= 12 {
		for f, doc := range files {
			for j, w := range words {
				if bytes.Contains(doc, w) {
					out[f] |= 1 << j
				}
			}
		}
		return out
	}
	longest, volume := 0, 0
	for _, doc := range files {
		longest = max(longest, len(doc))
		volume += len(doc) + 1
	}
	// Short terms should not rule out larger skips for long ones.
	ids := make([]int, 0, len(words))
	for _, span := range [...][2]int{{1, 2}, {3, 7}, {8, 1024}} {
		ids = ids[:0]
		for j, w := range words {
			if span[0] <= len(w) && len(w) <= min(span[1], longest) {
				ids = append(ids, j)
			}
		}
		if len(ids) <= 12 || volume <= 16384/len(ids) {
			for _, j := range ids {
				for f, doc := range files {
					if bytes.Contains(doc, words[j]) {
						out[f*stride+j/64] |= 1 << (j & 63)
					}
				}
			}
		} else if span[1] == 2 {
			shortCJ(files, words, ids, out, stride)
		} else {
			skipCJ(files, words, ids, out, stride)
		}
	}
	return out
}
