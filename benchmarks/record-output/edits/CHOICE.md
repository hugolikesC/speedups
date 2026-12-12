# Edit feed selection

**Choose C** using the [stated rule](PLAN.md). The [ten development streams](development.json) gave C a sum of 6.207 ms, followed by B at 6.438 ms. The difference is small. This comparison uses already familiar inputs. Keep C fixed for both Python versions and report the full table even if other methods are faster.

The [five candidates](choice.json) and version-assigning adapter passed [2,080 adversarial calls](G/README.md) each on CPython 3.10, 3.13 and 3.15. The two direct controls can refer to unchanged values in these prepared inputs. They would need an extra copy if a caller modified a submitted container. The version-assigning adapter recursively copies changed containers to preserve the public contract.
