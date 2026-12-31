package engine

import "math/big"

const shortLimit = 16

// Above the fixed threshold, even checking every earlier position on
// every step must cost at most a linear pass over the input states.
func directLimit(n, q int) int {
	limit := shortLimit
	for limit < 256 && q <= n/(4*limit*limit) {
		limit *= 2
	}
	return limit
}

// Links are one-based, with zero denoting an empty list.
type vertex struct {
	owner   int32
	child   int32
	sibling int32
	query   int32
}

type point struct {
	state int
	sum   int64
}

// A circuit costs at most 2*10^11 in absolute value. The other term
// costs at most 4*10^11. Either guard limits the product to 9*10^18.
func finish(z *big.Int, partial, laps, circuit int64) {
	if laps <= 45_000_000 || (circuit >= -9000 && circuit <= 9000) {
		z.SetInt64(partial + laps*circuit)
		return
	}
	z.Mul(big.NewInt(laps), big.NewInt(circuit))
	if partial != 0 {
		z.Add(z, big.NewInt(partial))
	}
}

// A bounded path buffer avoids any graph allocation for short requests.
// The bit mask can only request a search. Full state equality proves a repeat.
func shortWalk(next []int, cost []int64, start, steps int, sum *big.Int, path []point) int {
	var seen uint64
	var total int64
	v := start
	for i := 0; i < steps; i++ {
		bit := uint64(1) << uint(v&63)
		if seen&bit != 0 {
			for j := 0; j < i; j++ {
				if path[j].state == v {
					size := i - j
					hit := path[j+(steps-j)%size]
					sum.SetInt64(hit.sum + int64((steps-j)/size)*(total-path[j].sum))
					return hit.state
				}
			}
		}
		seen |= bit
		path[i] = point{v, total}
		total += cost[v]
		v = next[v]
	}
	sum.SetInt64(total)
	return v
}

// The first length entries are a cycle in forward order. The rest
// are the reverse path from cycle[phase] to the current tree vertex.
func answer(head int32, stack []point, length, phase int, distance, circuit int64,
	queries [][2]int64, states []int, sums []*big.Int) {
	depth := int64(len(stack) - length)
	for link := int(head); link != 0; {
		i := link - 1
		link = states[i] // consume the temporary link before writing the answer
		t := queries[i][1]
		if t < depth {
			hit := stack[len(stack)-1-int(t)]
			states[i] = hit.state
			sums[i].SetInt64(distance - hit.sum)
			continue
		}
		end := t - depth + int64(phase)
		size := int64(length)
		hit := stack[end%size]
		states[i] = hit.state
		finish(sums[i], distance+hit.sum-stack[phase].sum, end/size, circuit)
	}
}

// Solve returns the endpoint and the sum of departure costs for every request.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	if len(queries) == 0 {
		return states, sums
	}
	values := make([]big.Int, len(queries))
	var graph []vertex
	var roots []int
	var local [shortLimit]point
	buffer := local[:]
	limit := directLimit(len(next), len(queries))
	reached := 0

	for i, query := range queries {
		v, t := int(query[0]), query[1]
		z := &values[i]
		sums[i] = z
		switch {
		case t == 0:
			states[i] = v
			continue
		case t == 1:
			states[i] = next[v]
			z.SetInt64(cost[v])
			continue
		case next[v] == v:
			states[i] = v
			finish(z, 0, t, cost[v])
			continue
		case t == 2:
			w := next[v]
			states[i] = next[w]
			z.SetInt64(cost[v] + cost[w])
			continue
		case t <= int64(limit):
			if t > int64(len(buffer)) {
				buffer = make([]point, limit)
			}
			states[i] = shortWalk(next, cost, v, int(t), z, buffer)
			continue
		}

		if graph == nil {
			graph = make([]vertex, len(next))
		}
		states[i] = int(graph[v].query)
		graph[v].query = int32(i + 1)
		if graph[v].owner != 0 {
			continue
		}

		// Each new start has a unique tag. The first marked state either
		// closes this walk's cycle or joins an already recorded component.
		tag := int32(v + 1)
		end := v
		for graph[end].owner == 0 {
			graph[end].owner = tag
			reached++
			end = next[end]
		}
		if graph[end].owner == tag {
			roots = append(roots, end)
		}
		// Only the prefix before end is a new incoming tree path.
		for v != end {
			parent := next[v]
			graph[v].sibling = graph[parent].child
			graph[parent].child = int32(v + 1)
			v = parent
		}
	}

	stack := make([]point, 0, reached)
	for _, root := range roots {
		stack = stack[:0]
		var circuit int64
		for v := root; ; {
			stack = append(stack, point{v, circuit})
			circuit += cost[v]
			v = next[v]
			if v == root {
				break
			}
		}
		length := len(stack)
		for phase := 0; phase < length; phase++ {
			v := stack[phase].state
			var distance int64
			for {
				if graph[v].query != 0 {
					answer(graph[v].query, stack, length, phase, distance, circuit, queries, states, sums)
				}
				// Pop completed branches. The immutable successor is the
				// parent, so a separate stack of traversal frames is unnecessary.
				for graph[v].child == 0 && len(stack) > length {
					distance -= cost[v]
					v = next[v]
					stack = stack[:len(stack)-1]
				}
				if graph[v].child == 0 {
					break
				}
				child := int(graph[v].child) - 1
				graph[v].child = graph[child].sibling
				v = child
				distance += cost[v]
				stack = append(stack, point{v, distance})
			}
		}
	}
	return states, sums
}
