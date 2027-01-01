package main

import "bytes"

// Two-byte keys are injective on ASCII. Collisions only shorten
// shifts or add candidates, since every match gets a literal check.
func keyR(s []byte, i, q int) uint16 {
	k := uint16(s[i-1])<<7 ^ uint16(s[i])
	if q == 3 {
		k ^= uint16(s[i-2]) * 40503 & 32767
	}
	return k
}

type anchorR struct{ word, end, next int16 }

func matchR(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	for _, file := range files {
		total += len(file)
		longest = max(longest, len(file))
	}
	if total == 0 {
		return out
	}
	if len(words) <= 12 || int64(total+len(files))*int64(len(words)) <= 32768 {
		for i, file := range files {
			for j, w := range words {
				if bytes.Contains(file, w) {
					out[i*stride+j/64] |= 1 << uint(j&63)
				}
			}
		}
		return out
	}

	// Exclude a few short outliers so they don't limit every skip.
	var sizes [13]int
	for _, w := range words {
		sizes[min(len(w), 12)]++
	}
	m, small := 2, 0
	for m < 12 && small+sizes[m] <= 3 {
		small += sizes[m]
		m++
	}
	direct := make([]int, 0, sizes[1]+small)
	a := make([]anchorR, 0, len(words))
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		if len(w) < m {
			direct = append(direct, j)
		} else {
			a = append(a, anchorR{word: int16(j)})
		}
	}
	var seen [256]uint16
	for i, file := range files {
		if len(file) == 0 {
			continue
		}
		row := out[i*stride : (i+1)*stride]
		if sizes[1] > 24 {
			for _, b := range file {
				seen[b] = uint16(i + 1)
			}
		}
		for _, j := range direct {
			w := words[j]
			if len(w) == 1 && sizes[1] > 24 {
				if seen[w[0]] != uint16(i+1) {
					continue
				}
			} else if !bytes.Contains(file, w) {
				continue
			}
			row[j>>6] |= 1 << uint(j&63)
		}
	}
	if len(a) != 0 {
		scanR(files, words, a, m, stride, out)
	}
	return out
}

func scanR(files, words [][]byte, a []anchorR, m, stride int, out []uint64) {
	// Pick a rare endpoint for each m-byte window using a bounded sample.
	q := 2
	if m >= 4 {
		q = 3
	}
	table := make([]int16, 32768)
	left := 4096
	for _, file := range files {
		stop := min(len(file), left)
		for i := q - 1; i < stop; i++ {
			table[keyR(file, i, q)]++
		}
		left -= stop
		if left == 0 {
			break
		}
	}
	for j, p := range a {
		w := words[p.word]
		best := len(w) - 1
		score := table[keyR(w, best, q)]
		for i := best - 1; score != 0 && i >= m-1; i-- {
			if v := table[keyR(w, i, q)]; v < score {
				best, score = i, v
			}
		}
		a[j].end = int16(best)
		table[keyR(w, best, q)]++
	}

	// Wu-Manber shifts for the selected m-byte windows. The table
	// holds positive one-based candidate lists ending in an adjustment
	// to the full shift. The nearest earlier occurrence wins.
	clear(table)
	full := m - q + 1
	for _, p := range a {
		for d := 1; d < full; d++ {
			k := keyR(words[p.word], int(p.end)-d, q)
			table[k] = min(table[k], int16(d-full))
		}
	}
	install := func(j int) {
		k := keyR(words[a[j].word], int(a[j].end), q)
		a[j].next, table[k] = table[k], int16(j+1)
	}
	for j := range a {
		install(j)
	}
	var fallback func([]byte, []uint64, uint16)
	found := make([]int, 0, len(a))
	for f, file := range files {
		if len(file) < m {
			continue
		}
		row := out[f*stride : (f+1)*stride]
		// Limit verification work even for long shared prefixes or
		// repeated input. Only build the automaton if this limit trips.
		budget := len(file) + len(a)*2
	scan:
		for i := m - 1; i < len(file); {
			link := &table[keyR(file, i, q)]
			for *link > 0 {
				j := int(*link) - 1
				p, w := &a[j], words[a[j].word]
				start := i - int(p.end)
				if start >= 0 && start+len(w) <= len(file) && bytes.Equal(file[start:start+len(w)], w) {
					row[p.word>>6] |= 1 << uint(p.word&63)
					found = append(found, j)
					*link = p.next
					if len(found) == len(a) {
						break scan
					}
					continue
				}
				budget -= 1 + len(w)/16
				if budget < 0 {
					if fallback == nil {
						fallback = machineR(words)
					}
					fallback(file, row, uint16(f+1))
					break scan
				}
				link = &p.next
			}
			i += full + int(*link)
		}
		for _, j := range found {
			install(j)
		}
		found = found[:0]
	}
}

// Sparse Aho-Corasick for collision-heavy inputs. Each state stores
// its nearest terminal suffix. A document stamp visits each matching
// terminal once, including when many input terms are identical.
func machineR(words [][]byte) func([]byte, []uint64, uint16) {
	type state struct {
		child, next, fail, term int32
		stamp                   uint16
		b                       byte
	}
	n := 1
	for _, w := range words {
		n += len(w)
	}
	nodes := make([]state, 1, n)
	edges := make(map[int32]int32, n)
	ends := make([]int32, len(words))
	for j, w := range words {
		var s int32
		for _, b := range w {
			key := s<<8 | int32(b)
			t := edges[key]
			if t == 0 {
				t = int32(len(nodes))
				edges[key] = t
				nodes = append(nodes, state{b: b, next: nodes[s].child})
				nodes[s].child = t
			}
			s = t
		}
		nodes[s].term = s
		ends[j] = s
	}
	var roots [256]int32
	queue := make([]int32, 0, len(nodes))
	for t := nodes[0].child; t != 0; t = nodes[t].next {
		roots[nodes[t].b] = t
		queue = append(queue, t)
	}
	step := func(s int32, b byte) int32 {
		for ; s != 0; s = nodes[s].fail {
			t := nodes[s].child
			if t != 0 && nodes[t].b != b {
				t = edges[s<<8|int32(b)]
			}
			if t != 0 {
				return t
			}
		}
		return roots[b]
	}
	for i := 0; i < len(queue); i++ {
		s := queue[i]
		for t := nodes[s].child; t != 0; t = nodes[t].next {
			u := step(nodes[s].fail, nodes[t].b)
			nodes[t].fail = u
			if nodes[t].term == 0 {
				nodes[t].term = nodes[u].term
			}
			queue = append(queue, t)
		}
	}
	return func(file []byte, row []uint64, stamp uint16) {
		var s int32
		for _, b := range file {
			s = step(s, b)
			for t := nodes[s].term; t != 0 && nodes[t].stamp != stamp; t = nodes[nodes[t].fail].term {
				nodes[t].stamp = stamp
			}
		}
		for j, t := range ends {
			if nodes[t].stamp == stamp {
				row[j>>6] |= 1 << uint(j&63)
			}
		}
	}
}
