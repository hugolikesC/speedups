package main

import "bytes"

// Representatives and their duplicates use one-based word numbers.
type wordAY struct{ same, offset, seen uint16 }

func setAY(row []uint64, info []wordAY, id uint16) {
	for ; id != 0; id = info[id].same {
		bit := id - 1
		row[bit>>6] |= uint64(1) << (bit & 63)
	}
}

func scanAY(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	out := make([]uint64, len(files)*stride)
	total, longest := 0, 0
	if len(words) > 12 {
		for _, file := range files {
			total += len(file)
			longest = max(longest, len(file))
		}
		if longest == 0 {
			return out
		}
	}
	if int64(total)*int64(len(words)) <= 192<<10 {
		for i, file := range files {
			if len(file) == 0 {
				continue
			}
			for j, w := range words {
				if len(w) <= len(file) && bytes.Contains(file, w) {
					out[i*stride+j/64] |= uint64(1) << (j & 63)
				}
			}
		}
		return out
	}

	info := make([]wordAY, len(words)+1)
	known := make(map[string]uint16, len(words))
	var single [256]uint16
	ones := 0
	var short []uint16
	long := make([]uint16, 0, len(words))
	for j, w := range words {
		if len(w) > longest {
			continue
		}
		id := uint16(j + 1)
		if first := known[string(w)]; first != 0 {
			info[id].same, info[first].same = info[first].same, id
			continue
		}
		known[string(w)] = id
		switch len(w) {
		case 1:
			single[w[0]] = id
			ones++
		case 2, 3:
			short = append(short, id)
		default:
			long = append(long, id)
		}
	}
	// A few short literals can use the native byte searches directly.
	if ones > 0 && ones+len(short) <= 6 {
		for _, id := range single {
			if id != 0 {
				short = append(short, id)
			}
		}
	} else if ones > 0 {
		for i, file := range files {
			left, stamp := ones, uint16(i+1)
			for _, b := range file {
				if id := single[b]; id != 0 && info[id].seen != stamp {
					setAY(out[i*stride:], info, id)
					info[id].seen = stamp
					left--
					if left == 0 {
						break
					}
				}
			}
		}
	}

	// When a pass for short words is already necessary, let it take
	// four-byte words too so the other pass can skip more positions.
	if len(short) > 6 {
		keep := long[:0]
		for _, id := range long {
			if len(words[id-1]) == 4 || len(long) <= 6 {
				short = append(short, id)
			} else {
				keep = append(keep, id)
			}
		}
		long = keep
	}
	batchAY(files, words, short, info, out, stride, total, 2)
	batchAY(files, words, long, info, out, stride, total, 4)
	return out
}

// Each filter bit represents a 16-bit fingerprint. A positive bit leads to
// a short list of exact groups, then to the original literal for verification.
type bucketAY struct{ mask, head uint16 }
type linkAY struct {
	value     uint32
	key, next uint16
}

func groupAY(p []byte, width int) uint32 {
	if width == 2 {
		_ = p[1]
		return uint32(p[0]) | uint32(p[1])<<8
	}
	_ = p[3]
	return uint32(p[0]) | uint32(p[1])<<8 | uint32(p[2])<<16 | uint32(p[3])<<24
}

func keyAY(value uint32) uint16 {
	return uint16((value * 2654435769) >> 16)
}

func batchAY(files, words [][]byte, ids []uint16, info []wordAY, out []uint64, stride, total, width int) {
	if len(ids) == 0 {
		return
	}
	if len(ids) <= 6 {
		for i, file := range files {
			for _, id := range ids {
				if bytes.Contains(file, words[id-1]) {
					setAY(out[i*stride:], info, id)
				}
			}
		}
		return
	}
	// For every possible match, exactly one of jump consecutive group
	// starts in the word will land on a multiple of jump in the file.
	jump := 4
	for _, id := range ids {
		jump = min(jump, len(words[id-1])-width+1)
	}
	var freq [4096]uint16
	spacing := max(1, total>>13)
	for _, file := range files {
		for j := 0; j <= len(file)-width; j += spacing {
			freq[keyAY(groupAY(file[j:], width))>>4]++
		}
	}
	var buckets [4096]bucketAY
	links := make([]linkAY, 4*len(info))
	for _, id := range ids {
		w := words[id-1]
		// Choose a relatively infrequent run. These scores affect only
		// work, never which matches can be found.
		best, start, cost := 1<<30, 0, 0
		for k := 0; len(w)-width+1 > jump && k <= len(w)-width; k++ {
			cost += int(freq[keyAY(groupAY(w[k:], width))>>4])
			if k >= jump {
				cost -= int(freq[keyAY(groupAY(w[k-jump:], width))>>4])
			}
			if k+1 >= jump && cost < best {
				best, start = cost, k+1-jump
				if best == 0 {
					break
				}
			}
		}
		info[id].offset = uint16(start)
		for k := 0; k < jump; k++ {
			v := groupAY(w[start+k:], width)
			key := keyAY(v)
			b := &buckets[key>>4]
			// The low two bits of each reference encode the displacement.
			ref := id<<2 | uint16(k)
			links[ref] = linkAY{v, key, b.head}
			b.head = ref
			b.mask |= 1 << (key & 15)
			freq[key>>4]++
		}
	}
	for i, file := range files {
		row := out[i*stride : (i+1)*stride]
		stamp, left, work := uint16(i+1), len(ids), 0
		var removed uint16
		for j := 0; j <= len(file)-width && left > 0; j += jump {
			v := groupAY(file[j:], width)
			key := keyAY(v)
			b := &buckets[key>>4]
			if b.mask&(1<<(key&15)) == 0 {
				continue
			}
			ptr := &b.head
			for *ptr != 0 {
				ref := *ptr
				id := ref >> 2
				node, item := &links[ref], &info[id]
				work++
				if work > 2*j+512 {
					// Results are bits. Replaying the current file is safe.
					trieAY(files[i:], words, ids, info, out[i*stride:], stride)
					return
				}
				if item.seen != stamp {
					if node.value != v {
						ptr = &node.next
						continue
					}
					w := words[id-1]
					// The exact group can itself be the complete word.
					if len(w) > width {
						start := j - int(item.offset) - int(ref&3)
						end := start + len(w)
						if start < 0 || end > len(file) || file[start] != w[0] || file[end-1] != w[len(w)-1] {
							ptr = &node.next
							continue
						}
						work += len(w) >> 4
						if !bytes.Equal(file[start:end], w) {
							ptr = &node.next
							continue
						}
					}
					setAY(row, info, id)
					item.seen = stamp
					left--
				}
				// Other displacements of a hit are removed lazily.
				*ptr, node.next, removed = node.next, removed, ref
			}
			if b.head == 0 {
				b.mask = 0
			}
		}
		for removed != 0 {
			node := &links[removed]
			b := &buckets[node.key>>4]
			b.mask |= 1 << (node.key & 15)
			removed, node.next, b.head = node.next, b.head, removed
		}
	}
}

// Fallback for repetitive input or crowded buckets. Only nodes with two
// or more children allocate a table, at most one less than the leaf count.
type stateAY struct {
	edges                        *[256]int32
	child, sibling, fail, output int32
	word, seen                   uint16
	label                        byte
}

func edgeAY(t []stateAY, s int32, b byte) int32 {
	if edges := t[s].edges; edges != nil {
		return edges[b]
	}
	if u := t[s].child; u != 0 && t[u].label == b {
		return u
	}
	return 0
}

func followAY(t []stateAY, s int32, b byte) int32 {
	for {
		if u := edgeAY(t, s, b); u != 0 || s == 0 {
			return u
		}
		s = t[s].fail
	}
}

func trieAY(files, words [][]byte, ids []uint16, info []wordAY, out []uint64, stride int) {
	size := 1
	for _, id := range ids {
		size += len(words[id-1])
	}
	t := make([]stateAY, 1, size)
	for _, id := range ids {
		var s int32
		for _, c := range words[id-1] {
			u := edgeAY(t, s, c)
			if u == 0 {
				u = int32(len(t))
				prev := t[s].child
				t = append(t, stateAY{label: c, sibling: prev})
				if prev != 0 {
					if t[s].edges == nil {
						t[s].edges = new([256]int32)
						t[s].edges[t[prev].label] = prev
					}
					t[s].edges[c] = u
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
				f := followAY(t, t[s].fail, t[u].label)
				t[u].fail = f
				if t[f].word == 0 {
					f = t[f].output
				}
				t[u].output = f
			}
		}
	}
	for i, file := range files {
		row := out[i*stride : (i+1)*stride]
		stamp, left := uint16(i+1), len(ids)
		var s int32
		for _, c := range file {
			s = followAY(t, s, c)
			u := s
			if t[u].word == 0 {
				u = t[u].output
			}
			// A previously visited terminal already emitted its suffixes.
			for u != 0 && t[u].seen != stamp {
				setAY(row, info, t[u].word)
				t[u].seen = stamp
				left--
				u = t[u].output
			}
			if left == 0 {
				break
			}
		}
	}
}
