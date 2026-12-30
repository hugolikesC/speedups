# How many workers should run at once?

Twenty workers took 32.28 seconds across two queues of 30 jobs each. With 24 workers the same volume took 59.68 seconds. Every answer in those queues passed the delivery checks. It would be easy to conclude that four extra workers nearly doubled the cost of doing the work. The next comparison shows why that conclusion would be risky.

## Give the workers real jobs

The research collection needed an index. For each article, a reader should be able to find a question that leads to the result, then see a proposal for testing it under a different condition. The articles were all 4,000 characters long. A coordinator sent one article per assignment to an existing conversation. Every answer needed a quotation copied exactly from its source.

The first pass through the collection created the reader questions. The second proposed experiments on 240 of those articles. A separate review then checked both parts against each of 248 articles. The review caught a useful error in a cache example. One experiment asked what would happen after 13 consecutive misses. After the twelfth miss that program stops looking in the cache. We changed the question to count unfamiliar rows instead.

These are small independent tasks. A passing response had to arrive with the right identifier, a permitted decision, an exact excerpt and another field within the required limits. That last field held a question or a reason. The checks could verify the quote without deciding whether the reviewer had understood it.

## Count the entire wait

Each run began before starting a fresh client. It resumed conversations, dispatched the work, collected the answers and checked the responses. We divided accepted answers by that full time. Preparing a large group alone could take longer than finishing a smaller one.

With one job per worker, 24 led both index passes. Its combined rate was 72.12 accepted answers per minute. The 16-worker rate was 61.90 and the 32-worker rate was 40.83. A single exploratory group of 48 delivered 30.26 per minute. Its preparation took 18.45 seconds. Both groups of 24 reached their final answers in under 20 seconds each.

The next task supplied a queue. When a worker finished, the coordinator assigned the next article immediately. That mechanism allowed 20 workers to deliver 60 proposed experiments at 111.54 per minute over two runs. The 24-worker group was nearly as fast in one run. In the other, many replies arrived late together. No additional swap-out was recorded during either of those two 24-worker runs.

## Check the result in reverse order

For the review, we used 24 other workers and ran both counts in both modes. We reversed the order and left time between starts. In 40-job queues the totals for 80 reviews were 100.50 seconds at 20 and 105.72 at 24. The smaller group finished first in the first pair. The larger group won the second pair. One run with 20 workers took 76.8 seconds and another took 23.7. That difference was much bigger than the gap between the two totals.

For single batches of reviews, 24 led both passes at 69.49 per minute combined. Twenty averaged 58.96. For queues, 20 had the higher combined rate.

## How to choose a cap

Count work that can proceed independently. Compare the rates across real tasks, from preparation to accepted output. Try each count in different orders. When two settings are close, our rule favors the smaller group if it retains at least 90 percent of the stronger score. In a mixed workload, first measure how much of each task’s best rate each count retains, then use the lower fraction.

The [observations](RESULTS.md) include all 33 measured runs. A separate pilot tested collection. The [protocol](PLAN.md) explains the change to the memory rule after the first warning. These were short jobs on one account with a service outside the computer. The results cannot tell us why the delays occurred, predict a bill or set the right number of writers for a shared file.
