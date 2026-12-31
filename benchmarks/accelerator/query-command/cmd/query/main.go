// Command query computes a sum without executing the supplied formula as code.
package main

import (
	"fmt"
	"os"

	"speedups.local/query/command"
	"speedups.local/query/solver"
)

func main() {
	if err := command.Run(os.Args[1:], os.Stdin, os.Stdout, solver.Solve); err != nil {
		fmt.Fprintln(os.Stderr, "speedups-sum:", err)
		os.Exit(2)
	}
}
