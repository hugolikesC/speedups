package main

import "bytes"

func matchAS(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	// Direct searches need no heap table for a short list of words.
	var tiny [12]int
	if len(words) <= len(tiny) {
		for j := range words {
			tiny[j] = j
		}
		batchAS(files, words, tiny[:len(words)], out, stride, 0)
		return out
	}
	largest, total := 0, 0
	for _, f := range files {
		largest = max(largest, len(f))
		total += len(f)
	}
	// Short needles should not force single-byte steps for longer ones.
	ids := make([]int, len(words))
	left, right := 0, len(ids)
	for j, w := range words {
		if len(w) > largest {
			continue
		}
		if len(w) <= 3 {
			ids[left] = j
			left++
		} else {
			right--
			ids[right] = j
		}
	}
	batchAS(files, words, ids[:left], out, stride, total)
	batchAS(files, words, ids[right:], out, stride, total)
	return out
}

// A collision can shorten a shift or add a comparison, never establish a match.
func keyAS(b []byte, p, k int) uint16 {
	if k == 4 {
		b = b[p-4 : p]
		x := uint32(b[0]) | uint32(b[1])<<8 | uint32(b[2])<<16 | uint32(b[3])<<24
		return uint16((x * 0x9e3779b1) >> 16)
	}
	x := uint16(b[p-1])
	if k >= 2 {
		x |= uint16(b[p-2]) << 8
	}
	if k == 3 {
		x ^= uint16(b[p-3]) * 0x9e37
	}
	return x
}

type undoAS struct {
	link  *int16
	value int16
}

func batchAS(files, words [][]byte, ids []int, out []uint64, stride, total int) {
	if len(ids) == 0 || len(files) == 0 {
		return
	}
	if len(ids) <= 12 || total <= 65536/len(ids) {
		for i, f := range files {
			row := out[i*stride:]
			for _, j := range ids {
				if bytes.Contains(f, words[j]) {
					row[j/64] |= 1 << uint(j%64)
				}
			}
		}
		return
	}
	span, size := 32, 0
	for _, j := range ids {
		span = min(span, len(words[j]))
		size += len(words[j])
	}
	k := min(4, span)
	jump := span - k + 1
	mask := uint16(65535)
	if k == 1 {
		mask = 255
	} else if size < 2048 {
		mask = 8191
	}
	table := make([]int16, int(mask)+1)
	next := make([]int16, len(words))
	at := make([]int, len(words))
	// Choose a window of span bytes in each term. Prefer the suffix,
	// moving left if it shares a final block with an earlier term.
	for _, j := range ids {
		w := words[j]
		p := len(w)
		h := keyAS(w, p, k) & mask
		for p > span && table[h] > 0 {
			p--
			h = keyAS(w, p, k) & mask
		}
		at[j] = p
		next[j] = table[h]
		if next[j] <= 0 {
			next[j] = -1
		}
		table[h] = int16(j + 1)
		// A shift d<jump aligns the current block with the block d
		// places earlier in a window. Keep the least such displacement.
		for d := 1; d < jump; d++ {
			h = keyAS(w, p-d, k) & mask
			if table[h] == 0 || table[h] < -int16(d) {
				table[h] = -int16(d)
			}
		}
	}
	// Switch to Aho-Corasick if candidate checks outweigh an extra pass.
	budget := size*4 + 4096
	log := make([]undoAS, 0, len(ids))
	for i, f := range files {
		if len(f) < span {
			continue
		}
		row := out[i*stride:]
		budget += len(f)
		for p := span; p <= len(f); {
			h := keyAS(f, p, k) & mask
			v := table[h]
			if v == 0 {
				p += jump
				continue
			}
			if v < 0 {
				p -= int(v)
				continue
			}
			link := &table[h]
			for *link > 0 {
				j := int(*link) - 1
				q := p - at[j]
				w := words[j]
				budget -= len(w) + 8
				if budget < 0 {
					automatonAS(files[i:], words, ids, row, stride, size)
					return
				}
				if q >= 0 && q+len(w) <= len(f) && bytes.Equal(f[q:q+len(w)], w) {
					row[j/64] |= 1 << uint(j%64)
					log = append(log, undoAS{link, *link})
					*link = next[j]
				} else {
					link = &next[j]
				}
			}
			if len(log) == len(ids) {
				break
			}
			p++
		}
		// Removed terms cost nothing on later occurrences. A vacated
		// bucket keeps shift one because it may hide earlier blocks.
		for j := len(log) - 1; j >= 0; j-- {
			*log[j].link = log[j].value
		}
		log = log[:0]
	}
}

// Single-child paths use one edge per state. At most len(ids)-1
// branching nodes can require full transition tables.
type stateAS struct {
	branch                       *[256]int32
	first, sibling, fail, output int32
	terminal, seen               int16
	label                        byte
}
type trieAS []stateAS

func (a trieAS) stepAS(q int32, b byte, follow bool) int32 {
	for {
		j := a[q].first
		if t := a[q].branch; t != nil {
			j = t[b]
		} else if a[j].label != b {
			j = 0
		}
		if j != 0 || q == 0 || !follow {
			return j
		}
		q = a[q].fail
	}
}

func automatonAS(files, words [][]byte, ids []int, out []uint64, stride, size int) {
	a := make(trieAS, 1, size+1)
	dup := make([]int16, len(words))
	for _, j := range ids {
		q := int32(0)
		for _, b := range words[j] {
			child := a.stepAS(q, b, false)
			if child == 0 {
				prev := a[q].first
				child = int32(len(a))
				a = append(a, stateAS{label: b, sibling: prev})
				if prev != 0 {
					if a[q].branch == nil {
						a[q].branch = new([256]int32)
						a[q].branch[a[prev].label] = prev
					}
					a[q].branch[b] = child
				}
				a[q].first = child
			}
			q = child
		}
		dup[j] = a[q].terminal
		a[q].terminal = int16(j + 1)
	}
	// Breadth-first order ensures suffix links are complete before use.
	queue := make([]int32, 1, len(a))
	for i := 0; i < len(queue); i++ {
		q := queue[i]
		for j := a[q].first; j != 0; j = a[j].sibling {
			queue = append(queue, j)
			if q != 0 {
				a[j].fail = a.stepAS(a[q].fail, a[j].label, true)
			}
			a[j].output = a[a[j].fail].output
			if a[j].terminal != 0 {
				a[j].output = j
			}
		}
	}
	for i, f := range files {
		q := int32(0)
		row := out[i*stride:]
		stamp := int16(i + 1)
		left := len(ids)
		for _, b := range f {
			q = a.stepAS(q, b, true)
			// Seeing a terminal also covers all its terminal suffixes.
			for j := a[q].output; j != 0 && a[j].seen != stamp; j = a[a[j].fail].output {
				a[j].seen = stamp
				for id := a[j].terminal; id > 0; {
					k := int(id) - 1
					row[k/64] |= 1 << uint(k%64)
					id = dup[k]
					left--
				}
			}
			if left == 0 {
				break
			}
		}
	}
}
