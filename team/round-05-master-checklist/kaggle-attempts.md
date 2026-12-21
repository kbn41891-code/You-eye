# Mistral's round 2 job on Kaggle: attempts

1. 2026-12-20: CUDA out of memory on the first prompt (about 14k tokens). Plain attention needs a 12.5 GiB table of
   every token against every other, and a T4 has 15 GiB.
2. 2026-12-21: the attention backends were restricted to the memory-efficient one. Every item failed with "Invalid
   backend": on a T4 with this model (grouped-query attention), only the plain backend runs. The job stopped after
   8 minutes, with no answers lost because none were made.
3. 2026-12-21: the prompt is now read 2,048 tokens at a time into the cache. Tested here first on tiny models of both
   kinds (text-only Mistral and the text-and-image Mistral3): greedy output was identical to reading the prompt in
   one pass.
