"""Exercise a complete non-sleep workload with and without task selection."""
import asyncio
import unittest
import zlib
from concurrent.futures import ThreadPoolExecutor

if __package__:
    from .chunks import compile_groups, sample, specific, tables
else:
    from chunks import compile_groups, sample, specific, tables


class CompressionTest(unittest.TestCase):
    def test_recover_tables_in_target_and_chunk_order(self):
        groups = sample(1)
        groups["empty"] = ()
        plan, data = compile_groups(groups)

        async def compare():
            with ThreadPoolExecutor(max_workers=2) as pool:
                for wanted in [(), ("empty",), ("group3", "group0", "group3")]:
                    expected = tuple(
                        tuple((len(buf), zlib.crc32(buf))
                              for buf in map(zlib.compress, groups[g]))
                        for g in wanted
                    )
                    self.assertEqual(specific(groups, wanted), expected)
                    self.assertEqual(specific(groups, wanted, pool), expected)
                    for policy in ("serial", "levels", "fifo", "critical"):
                        output = await tables(plan, data, wanted, pool, 2, policy)
                        self.assertEqual(output, expected)

        asyncio.run(compare())


if __name__ == "__main__":
    unittest.main()
