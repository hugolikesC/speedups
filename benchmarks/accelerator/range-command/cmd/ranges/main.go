// Command ranges computes one exact nested sum.
package main

import (
	"fmt"
	"os"

	"speedups.local/ranges/command"
	"speedups.local/ranges/solver"
)

func main() {
	if err := command.Run(os.Args[1:], os.Stdin, os.Stdout, solver.Solve); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
