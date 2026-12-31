// Command trial runs trusted development cases and checks every returned integer.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"math/big"
	"os"
	"time"

	"speedups.local/query/schema"
)

type complete func([][]schema.Row, []schema.Edge, *schema.Expr) *big.Int
type checked func([][]schema.Row, []schema.Edge, *schema.Expr) (int64, bool)
type problem struct {
	ID     int
	Source string
	Tables json.RawMessage
	Answer string
	Order  []string
}
type reading struct {
	ID       int      `json:"id"`
	Times    []int64  `json:"ns"`
	Declined []string `json:"declined"`
}

func run(p *problem, partial bool) (reading, error) {
	result := reading{ID: p.ID, Declined: []string{}}
	q, err := schema.Parse(p.Source)
	if err != nil {
		return result, err
	}
	rows, err := q.Read(bytes.NewReader(p.Tables))
	if err != nil {
		return result, err
	}
	declined := map[string]bool{}
	for pos, k := range p.Order {
		var elapsed int64
		var out *big.Int
		success := true
		if fn := exact[k]; fn != nil {
			start := time.Now()
			out = fn(rows, q.Edges, q.Formula)
			elapsed = time.Since(start).Nanoseconds()
		} else if fn := fast[k]; fn != nil {
			start := time.Now()
			value, ok := fn(rows, q.Edges, q.Formula)
			elapsed = time.Since(start).Nanoseconds()
			out, success = big.NewInt(value), ok
		} else if partial {
			continue
		} else {
			return result, fmt.Errorf("no solver %s", k)
		}
		if !success {
			if !declined[k] {
				result.Declined = append(result.Declined, k)
			}
			declined[k] = true
		} else if out == nil || out.String() != p.Answer {
			return result, fmt.Errorf("solver %s at position %d returned %v, expected %s", k, pos, out, p.Answer)
		}
		if elapsed < 0 {
			return result, fmt.Errorf("negative clock reading")
		}
		result.Times = append(result.Times, elapsed)
	}
	return result, nil
}

func runAll() error {
	partial := len(os.Args) == 2 && os.Args[1] == "--partial"
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 65536), 2*schema.MaxBytes)
	encoder := json.NewEncoder(os.Stdout)
	for scanner.Scan() {
		var p problem
		if err := json.Unmarshal(scanner.Bytes(), &p); err != nil {
			return err
		}
		r, err := run(&p, partial)
		if err != nil {
			return fmt.Errorf("job %d: %w", p.ID, err)
		}
		if err := encoder.Encode(r); err != nil {
			return err
		}
	}
	return scanner.Err()
}

func main() {
	if err := runAll(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
