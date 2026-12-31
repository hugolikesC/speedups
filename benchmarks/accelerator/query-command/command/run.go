// Package command contains the one-shot interface shared by selected and research builds.
package command

import (
	"fmt"
	"io"
	"math/big"
	"os"

	"speedups.local/query/schema"
)

type Solve func([][]schema.Row, []schema.Edge, *schema.Expr) *big.Int

// Run computes the requested sum. The output contains one signed decimal and a newline.
func Run(args []string, input io.Reader, output io.Writer, solve Solve) error {
	if len(args) != 2 {
		return fmt.Errorf("usage: speedups-sum 'sum(...)' tables.json (use - for stdin)")
	}
	q, err := schema.Parse(args[0])
	if err != nil {
		return fmt.Errorf("formula: %w", err)
	}
	if args[1] != "-" {
		f, e := os.Open(args[1])
		if e != nil {
			return e
		}
		defer f.Close()
		input = f
	}
	rows, err := q.Read(input)
	if err != nil {
		return err
	}
	for _, r := range rows {
		if len(r) == 0 {
			_, err = fmt.Fprintln(output, 0)
			return err
		}
	}
	answer := solve(rows, q.Edges, q.Formula)
	if answer == nil {
		return fmt.Errorf("solver did not return an integer")
	}
	_, err = fmt.Fprintln(output, answer.String())
	return err
}
