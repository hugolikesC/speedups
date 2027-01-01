package main

import "bytes"

// IDs are one-based. A representative holds all equal words in a chain.
func markD(row []uint64, same []uint16, id uint16) {
	for ; id != 0; id = same[id] {
		bit := id - 1
		row[bit>>6] |= uint64(1) << (bit & 63)
	}
}

func scanD(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	if len(words) > 12 {
		for _, data := range files {
			total += len(data)
			longest = max(longest, len(data))
		}
	}
	// Small requests avoid the index. Recheck each group after deduplication.
	if len(words) <= 12 || int64(total)*int64(len(words)) <= 256<<10 {
		for i, data := range files {
			if len(data) == 0 {
				continue
			}
			for j, w := range words {
				if bytes.Contains(data, w) {
					out[i*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}

	same := make([]uint16, len(words)+1)
	known := make(map[string]uint16, len(words))
	var group [4][]uint16
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := known[string(w)]; first != 0 {
			same[id], same[first] = same[first], id
			continue
		}
		known[string(w)] = id
		size := min(3, len(w))
		group[size] = append(group[size], id)
	}
	for size, ids := range group {
		if len(ids) == 0 {
			continue
		}
		if len(ids) <= 12 || total <= (256<<10)/len(ids) {
			for i, data := range files {
				if len(data) < size {
					continue
				}
				for _, id := range ids {
					if bytes.Contains(data, words[id-1]) {
						markD(out[i*stride:], same, id)
					}
				}
			}
		} else if size < 3 {
			shortD(files, words, ids, same, out, stride, size)
		} else {
			pairsD(files, words, ids, same, out, stride, total)
		}
	}
	return out
}

// A one- or two-byte token is itself an exact key. Roll by one byte
// here, since two-byte words can begin at either alignment.
func shortD(files, words [][]byte, ids, same []uint16, out []uint64, stride, size int) {
	index := make([]uint16, 1<<(8*size))
	mask := uint16(len(index) - 1)
	for _, id := range ids {
		var k uint16
		for _, b := range words[id-1] {
			k = k<<8 | uint16(b)
		}
		index[k] = id
	}
	seen := make([]uint16, len(same))
	for i, data := range files {
		if len(data) < size {
			continue
		}
		left, stamp := len(ids), uint16(i+1)
		var k uint16
		if size == 2 {
			k = uint16(data[0])
			data = data[1:]
		}
		for _, b := range data {
			k = (k<<8 | uint16(b)) & mask
			if id := index[k]; id != 0 && seen[id] != stamp {
				seen[id] = stamp
				markD(out[i*stride:], same, id)
				left--
				if left == 0 {
					break
				}
			}
		}
	}
}

type anchorD struct{ prev, next, key, offset uint16 }

func linkD(head []uint16, a []anchorD, p uint16) {
	key := a[p].key
	next := head[key]
	a[p].prev, a[p].next = 0, next
	if next != 0 {
		a[next].prev = p
	}
	head[key] = p
}

func unlinkD(head []uint16, a []anchorD, p uint16) {
	e := a[p]
	if e.prev == 0 {
		head[e.key] = e.next
	} else {
		a[e.prev].next = e.next
	}
	if e.next != 0 {
		a[e.next].prev = e.prev
	}
}

func keyD(b []byte) uint16 { return uint16(b[0]) | uint16(b[1])<<8 }

func pairsD(files, words [][]byte, ids, same []uint16, out []uint64, stride, total int) {
	// Sample only aligned pairs. Carry the sampling offset across files,
	// discarding each odd trailing byte. At most 32768 pairs plus 8192
	// anchor choices contribute to any one counter.
	score := make([]uint16, 1<<16)
	step := 2 * ((total >> 15) | 1)
	pos := 0
	for _, data := range files {
		for ; pos+1 < len(data); pos += step {
			score[keyD(data[pos:])]++
		}
		pos -= len(data) &^ 1
	}

	// Every length >= 3 offers an even and an odd offset. For either
	// possible match start, exactly one chosen pair lies on our scan.
	a := make([]anchorD, 2*len(same))
	var need [1025]uint16
	for _, id := range ids {
		w := words[id-1]
		need[len(w)]++
		for parity := 0; parity < 2; parity++ {
			best, key := parity, keyD(w[parity:])
			for j := parity + 2; j+1 < len(w) && score[key] != 0; j += 2 {
				if k := keyD(w[j:]); score[k] < score[key] {
					best, key = j, k
				}
			}
			score[key]++
			p := id*2 + uint16(parity)
			a[p] = anchorD{key: key, offset: uint16(best)}
		}
	}
	// Reuse the frequency table as the list heads. The low bit of an
	// anchor ID is its parity, so toggling that bit locates its twin.
	head := score
	clear(head)
	for _, id := range ids {
		linkD(head, a, id*2)
		linkD(head, a, id*2+1)
	}
	for j := 1; j < len(need); j++ {
		need[j] += need[j-1]
	}

	found := make([]uint16, 0, len(ids))
	for i, data := range files {
		left := need[min(len(data), 1024)]
		if left == 0 {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		work := 0
	scan:
		for base := 0; base+1 < len(data); base += 8 {
			b := data[base:]
			// Skip eight bytes when all four aligned buckets are empty.
			// Reload live heads on a hit, since earlier matches unlink twins.
			if len(b) >= 8 &&
				head[keyD(b)]|head[keyD(b[2:])]|head[keyD(b[4:])]|head[keyD(b[6:])] == 0 {
				continue
			}
			stop := min(len(data), base+8)
			for j := base; j+1 < stop; j += 2 {
				for p := head[keyD(data[j:])]; p != 0; p = a[p].next {
					work++
					if work > 2*j+256 {
						// Existing bits are exact. Replay this file using OR.
						fallbackD(files[i:], words, ids, same, out[i*stride:], stride, &need)
						return
					}
					start := j - int(a[p].offset)
					twin := a[p^1]
					other := start + int(twin.offset)
					if start < 0 || other+1 >= len(data) || keyD(data[other:]) != twin.key {
						continue
					}
					// The two exact pairs already cover a three-byte word.
					id := p >> 1
					word := words[id-1]
					if len(word) > 3 {
						end := start + len(word)
						if end > len(data) {
							continue
						}
						work += len(word) >> 4
						if !bytes.Equal(data[start:end], word) {
							continue
						}
					}
					markD(row, same, id)
					// The twin can be p's immediate successor in this
					// bucket. Unlink it first, then preserve p's next link.
					unlinkD(head, a, p^1)
					unlinkD(head, a, p)
					found = append(found, id)
					left--
					if left == 0 {
						break scan
					}
				}
			}
		}
		if i+1 == len(files) {
			return
		}
		for _, id := range found {
			linkD(head, a, id*2)
			linkD(head, a, id*2+1)
		}
		found = found[:0]
	}
}

// On heavily repeated pairs switch once to Aho-Corasick. Only branching
// prefixes have tables. There are at most 4095 of these and at most
// 262145 states, so the trie uses about 12 MiB at most on 64-bit systems.
type stateD struct {
	table                        *[256]int32
	child, sibling, fail, output int32
	word, seen                   uint16
	label                        byte
}

func edgeD(t []stateD, s int32, b byte) int32 {
	if tab := t[s].table; tab != nil {
		return tab[b]
	}
	if u := t[s].child; u != 0 && t[u].label == b {
		return u
	}
	return 0
}

func followD(t []stateD, s int32, b byte) int32 {
	for {
		if u := edgeD(t, s, b); u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func fallbackD(files, words [][]byte, ids, same []uint16, out []uint64, stride int, need *[1025]uint16) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := make([]stateD, 1, size)
	for _, id := range ids {
		var s int32
		for _, b := range words[id-1] {
			u := edgeD(t, s, b)
			if u == 0 {
				u = int32(len(t))
				first := t[s].child
				t = append(t, stateD{label: b, sibling: first})
				if first != 0 {
					if t[s].table == nil {
						t[s].table = new([256]int32)
						t[s].table[t[first].label] = first
					}
					t[s].table[b] = u
				}
				t[s].child = u
			}
			s = u
		}
		t[s].word = id
	}

	// In breadth-first order the longest terminal suffix of each
	// failure state is already known.
	q := make([]int32, 1, len(t))
	for i := 0; i < len(q); i++ {
		s := q[i]
		t[s].output = t[t[s].fail].output
		if t[s].word != 0 {
			t[s].output = s
		}
		for u := t[s].child; u != 0; u = t[u].sibling {
			if s != 0 {
				t[u].fail = followD(t, t[s].fail, t[u].label)
			}
			q = append(q, u)
		}
	}
	for i, data := range files {
		left := need[min(len(data), 1024)]
		if left == 0 {
			continue
		}
		stamp := uint16(i + 1)
		var s int32
		for _, b := range data {
			s = followD(t, s, b)
			// Seeing a terminal earlier implies seeing all its suffixes.
			for u := t[s].output; u != 0 && t[u].seen != stamp; u = t[t[u].fail].output {
				t[u].seen = stamp
				markD(out[i*stride:], same, t[u].word)
				left--
			}
			if left == 0 {
				break
			}
		}
	}
}
