package main

import "bytes"

// One-based IDs link duplicate words and terminal suffixes.
type termBP struct {
	word                    []byte
	duplicate, suffix, seen uint16
}

func reportBP(row []uint64, terms []termBP, id uint16) {
	for ; id != 0; id = terms[id].duplicate {
		b := id - 1
		row[b/64] |= uint64(1) << (b % 64)
	}
}

type stateBP struct {
	child, sibling, fail uint32
	output               uint16
	label, degree        byte
	table                *[256]uint32
}

func edgeBP(states []stateBP, v uint32, c byte) uint32 {
	p := &states[v]
	if p.table != nil {
		return p.table[c]
	}
	for j := p.child; j != 0; j = states[j].sibling {
		if states[j].label == c {
			return j
		}
	}
	return 0
}

func stepBP(states []stateBP, v uint32, c byte) uint32 {
	for {
		next := edgeBP(states, v, c)
		if next != 0 || v == 0 {
			return next
		}
		v = states[v].fail
	}
}

// Aho-Corasick with dense rows for the first two levels and states with
// four or more children. At most 4096 leaves allow only 1365 such forks.
func compileBP(terms []termBP, ids []uint16, total int) []stateBP {
	states := make([]stateBP, 1, total+1)
	states[0].table = new([256]uint32)
	for _, id := range ids {
		var cur uint32
		for _, c := range terms[id].word {
			if to := edgeBP(states, cur, c); to != 0 {
				cur = to
				continue
			}
			next := uint32(len(states))
			states = append(states, stateBP{label: c, sibling: states[cur].child})
			p := &states[cur]
			p.child = next
			if p.table != nil {
				p.table[c] = next
			} else {
				p.degree++
				if p.degree == 4 {
					p.table = new([256]uint32)
					for j := p.child; j != 0; j = states[j].sibling {
						p.table[states[j].label] = j
					}
				}
			}
			cur = next
		}
		states[cur].output = id
	}

	// Breadth-first order resolves shorter suffixes first.
	queue := make([]uint32, 1, len(states))
	for i := 0; i < len(queue); i++ {
		v := queue[i]
		p := &states[v]
		for j := p.child; j != 0; j = states[j].sibling {
			queue = append(queue, j)
			q := &states[j]
			if v == 0 {
				// Complete the first two byte transitions from the root.
				if q.child == 0 {
					q.table = states[0].table
					continue
				}
				if q.table == nil {
					q.table = new([256]uint32)
				}
				*q.table = *states[0].table
				for k := q.child; k != 0; k = states[k].sibling {
					q.table[states[k].label] = k
				}
				continue
			}
			q.fail = stepBP(states, p.fail, q.label)
			shorter := states[q.fail].output
			if q.output == 0 {
				q.output = shorter
			} else {
				terms[q.output].suffix = shorter
			}
		}
	}
	return states
}

func scanBP(f []byte, row []uint64, states []stateBP, terms []termBP, stamp uint16, remaining int) {
	var v uint32
	for _, c := range f {
		if tab := states[v].table; tab != nil && tab[c] != 0 {
			v = tab[c]
		} else if v == 0 {
			continue
		} else {
			v = stepBP(states, v, c)
		}
		// Every reported terminal already has all its suffixes marked.
		for j := states[v].output; j != 0 && terms[j].seen != stamp; j = terms[j].suffix {
			reportBP(row, terms, j)
			terms[j].seen = stamp
			remaining--
			if remaining == 0 {
				return
			}
		}
	}
}

// On short files the fixed cost of separate searches matters more.
func limitBP(n int) int { return max(8, 32*n/(n+32)) }

func matchBP(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	longest, work := 0, 0
	if len(words) > 8 {
		for _, f := range files {
			longest = max(longest, len(f))
			work += len(f) + 16
		}
	}
	if len(words) <= 8 || work <= 16384/len(words) {
		for i, f := range files {
			for j, w := range words {
				if bytes.Contains(f, w) {
					out[i*stride+j/64] |= uint64(1) << (j % 64)
				}
			}
		}
		return out
	}
	return planBP(files, words, out, stride, longest)
}

func planBP(files, words [][]byte, out []uint64, stride, longest int) []uint64 {
	terms := make([]termBP, len(words)+1)
	first := make(map[string]uint16, len(words))
	var end [1026]uint16
	total := 0
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if prev := first[string(w)]; prev != 0 {
			terms[id].duplicate, terms[prev].duplicate = terms[prev].duplicate, id
			continue
		}
		first[string(w)] = id
		terms[id].word = w
		end[len(w)]++
		total += len(w)
	}
	if total == 0 {
		return out
	}

	// Counting sort by length. After placing the words, end[L+1]
	// counts all words short enough to occur in L bytes.
	for i := 1; i < len(end); i++ {
		end[i] += end[i-1]
	}
	ids := make([]uint16, len(first))
	for j, t := range terms {
		if n := len(t.word); n != 0 {
			end[n]--
			ids[end[n]] = uint16(j)
		}
	}

	// Compare estimated excess scan work with one-time setup.
	var spare int64
	for _, f := range files {
		n := len(f)
		k := int(end[min(1025, n+1)])
		spare += int64(max(0, k-limitBP(n))) * int64(n+32)
	}
	shared := spare > int64(64*total+4096)
	var states []stateBP
	for i, f := range files {
		n := len(f)
		k := int(end[min(1025, n+1)])
		if k == 0 {
			continue
		}
		row := out[i*stride:]
		stamp := uint16(i + 1)
		limit := limitBP(n)
		remaining, probe := k, 0
		if shared && k > limit {
			// Many long documents contain almost all requested words
			// near the start. Spend at most one file's worth of probes.
			probe = min(4096, n/k)
			if probe >= 64 {
				// A hit's shorter suffixes have all been probed first.
				misses := 0
				for _, id := range ids[:k] {
					if bytes.Contains(f[:probe], terms[id].word) {
						reportBP(row, terms, id)
						terms[id].seen = stamp
						remaining--
					} else {
						misses++
						if misses > limit {
							break
						}
					}
				}
			}
			if remaining > limit {
				if states == nil {
					states = compileBP(terms, ids, total)
				}
				scanBP(f, row, states, terms, stamp, remaining)
				continue
			}
		}
		for _, id := range ids[:k] {
			t := &terms[id]
			if t.seen == stamp {
				continue
			}
			// For a prefix miss, keep enough overlap for a straddling hit.
			start := max(0, probe-len(t.word)+1)
			if bytes.Contains(f[start:], t.word) {
				reportBP(row, terms, id)
			}
		}
	}
	return out
}
