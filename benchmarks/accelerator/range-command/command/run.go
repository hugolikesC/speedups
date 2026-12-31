// Package command reads one expression and a small object of integers.
package command

import (
	"errors"
	"fmt"
	"io"
	"math/big"
	"os"

	"speedups.local/ranges/schema"
)

type Solver func([][]int64, *schema.Expr) *big.Int

func Run(args []string, input io.Reader, output io.Writer, solve Solver) error {
	if len(args) != 2 {
		return errors.New("expected FORMULA FILE (use - for stdin)")
	}
	if args[1] != "-" {
		f, err := os.Open(args[1])
		if err != nil {
			return err
		}
		defer f.Close()
		input = f
	}
	params, err := schema.Read(input)
	if err != nil {
		return err
	}
	bounds, tree, err := schema.Parse(args[0], params)
	if err != nil {
		return err
	}
	answer := solve(bounds, tree)
	if answer == nil {
		return errors.New("no result")
	}
	_, err = fmt.Fprintln(output, answer)
	return err
}
