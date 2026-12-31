// Package engine answers batches of deterministic workflow queries.
package engine

import (
	"math/big"
	"math/bits"
)

// Each result has its own integer and bounded backing slice. A product
// of two signed 64-bit inputs takes at most 128 bits on either word size.
type resultSlot struct {
	value big.Int
	words [128 / bits.UintSize]big.Word
}

type arithmetic struct {
	x, y big.Int
}

func (a *arithmetic) store(z *big.Int, ticks, laps, rate, rest int64) {
	// The complete laps and the remainder cover disjoint departures.
	if ticks <= (1<<63-1)/1_000_000 || rate == 0 || laps == 0 {
		z.SetInt64(laps*rate + rest)
		return
	}
	z.Mul(a.x.SetInt64(laps), a.y.SetInt64(rate))
	if rest != 0 {
		z.Add(z, a.x.SetInt64(rest))
	}
}

type trace struct {
	origin, contact int32
}

// Solve follows only the union of paths needed by the batch. A forward
// trace stops when it first reaches any previously discovered vertex.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	end := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	slots := make([]resultSlot, len(queries))
	var calc arithmetic
	var heads, degree, child []int32
	var traces []trace
	reached := 0
	for i, request := range queries {
		v, ticks := int(request[0]), request[1]
		slot := &slots[i]
		sums[i] = slot.value.SetBits(slot.words[:])
		if ticks == 0 {
			end[i] = v
			continue
		}
		w := next[v]
		switch {
		case ticks == 1:
			end[i] = w
			sums[i].SetInt64(cost[v])
			continue
		case v == w:
			end[i] = v
			calc.store(sums[i], ticks, ticks, cost[v], 0)
			continue
		case ticks == 2:
			end[i] = next[w]
			sums[i].SetInt64(cost[v] + cost[w])
			continue
		case next[w] == w:
			end[i] = w
			calc.store(sums[i], ticks, ticks-1, cost[w], cost[v])
			continue
		case next[w] == v:
			end[i] = v
			var rest int64
			if ticks&1 != 0 {
				end[i], rest = w, cost[v]
			}
			calc.store(sums[i], ticks, ticks/2, cost[v]+cost[w], rest)
			continue
		case ticks == 3:
			// The cases above exclude any repeated departure here.
			u := next[w]
			end[i] = next[u]
			sums[i].SetInt64(cost[v] + cost[w] + cost[u])
			continue
		}

		if heads == nil {
			n := len(next)
			data := make([]int32, 3*n)
			heads, degree, child = data[:n], data[n:2*n], data[2*n:]
			traces = make([]trace, 0, min(n, len(queries)))
		}
		// Use the answer index as a temporary link. Zero ends a list.
		end[i] = int(heads[v])
		heads[v] = int32(i + 1)
		if degree[v] != 0 {
			continue
		}
		// Store one plus the indegree within the reached subgraph.
		degree[v] = 1
		origin := int32(v)
		for {
			reached++
			w = next[v]
			if degree[w] != 0 {
				degree[w]++
				traces = append(traces, trace{origin, int32(w)})
				break
			}
			degree[w] = 2
			v = w
		}
	}
	if reached == 0 {
		return end, sums
	}

	// All sources must be trace origins. Peel each available chain,
	// retaining reversed edges only in the trees. Once peeled, the old
	// degree stores the next sibling encoded as a strictly negative number.
	for _, tr := range traces {
		for v := tr.origin; degree[v] == 1; {
			parent := int32(next[v])
			degree[v] = -1 - child[parent]
			child[parent] = v + 1
			degree[parent]--
			v = parent
		}
	}

	// Each component's first trace contacts its cycle. Other contacts
	// may lie in trees or refer to cycles already processed.
	path := make([]int32, reached)
	prefix := make([]int64, reached+1)
	for _, tr := range traces {
		if degree[tr.contact] <= 0 {
			continue
		}
		size := 0
		for v := tr.contact; degree[v] > 0; v = int32(next[v]) {
			degree[v] = 0
			path[size] = v
			prefix[size+1] = prefix[size] + cost[v]
			size++
		}
		rate := prefix[size]
		for position, root := range path[:size] {
			if heads[root] == 0 && child[root] == 0 {
				continue
			}
			// Keep the cycle first and the current outward path after it.
			// At depth d the tree vertex lies at path[size+d-1].
			v, depth := root, 0
			for {
				for link := heads[v]; link != 0; {
					i := int(link) - 1
					link = int32(end[i])
					ticks := queries[i][1]
					left := ticks - int64(depth)
					if left < 0 {
						stop := size - int(left)
						end[i] = int(path[stop-1])
						sums[i].SetInt64(prefix[size+depth] - prefix[stop])
						continue
					}
					var laps int64
					if left >= int64(size) {
						laps = left / int64(size)
						left -= laps * int64(size)
					}
					at := position + int(left)
					rest := prefix[size+depth] - rate
					if at >= size {
						at -= size
						rest += rate
					}
					rest += prefix[at] - prefix[position]
					end[i] = int(path[at])
					calc.store(sums[i], ticks, laps, rate, rest)
				}

				// Consume one child at a time. Forward edges supply the
				// parent when the traversal backs up to find a sibling.
				for child[v] == 0 && depth > 0 {
					v = int32(next[v])
					depth--
				}
				if child[v] == 0 {
					break
				}
				u := child[v] - 1
				child[v] = -1 - degree[u]
				path[size+depth] = u
				prefix[size+depth+1] = prefix[size+depth] + cost[u]
				v, depth = u, depth+1
			}
		}
	}
	return end, sums
}
