# IJ-SLM-1.3 residual numerical atlas

K0 replayed all 1,920 archived pair dispositions from 2,400 physical completions. The offline replay issued zero GPU requests. It verified the frozen public prompt roster, archive file digests, loaded engine identities and token sequences. The historical comparison combines prefix and sampled token equality, ordered top-32 IDs and an absolute log-probability tolerance of 1e-5.

| Weight | Off failures in R0 | Off failures in R1-strict | Matched failure identities | Token changes per Off profile |
|---|---:|---:|---:|---:|
| Original | 4/120 | 4/120 | 4 | 0 |
| OpenCode | 20/120 | 20/120 | 20 | 0 |
| Pi | 12/120 | 12/120 | 12 | 0 |
| Hermes | 12/120 | 12/120 | 12 | 0 |

A pair identity is the weight, prompt ID and repeat index. Both runtimes have the same failure set. All 48 matches have identical initial score hashes across runtimes and identical repeat score hashes across runtimes. For each matched pair the initial and repeat hashes differ from each other. The recorded top-32 score arrays therefore differ in the same way across the two runtimes, with matching error magnitudes if recovered. Their actual magnitudes are unavailable from the archive. This localizes the residual away from a difference introduced solely by the strict server parser for these matched requests.

The repeat runner saved initial ranked arrays, repeated token sequences, repeat score hashes and final comparison verdicts. The four private run folders contain the same reports, launch logs and counters. They contain no repeat score arrays. For the 96 Off failures the initial margins are recoverable by token position. Changed rank positions, repeat margins, absolute deltas and the distribution of error are unknown. A numerics FAIL does not distinguish a rank change from a tolerance breach or another condition in the historical predicate. Off sampled tokens repeated in all 960 pairs. The pre-sampling top-1 decision and any downstream application decision are separate. These were raw four-token completions without tool or semantic evaluation.

In both Auto profiles the 480 numerical comparisons failed. Four Pi pairs per runtime changed all four sampled tokens, all at `TCV3-D-authorization-002`. Those records establish token-sequence instability within the measured scope. A sampling mechanism and any semantic effect are unmeasured.

The archived atlas is ready. Full quantitative detail for historical failures remains **BLOCKED** by the discarded arrays. Targeted replay can measure new failures under new run identities while retaining the historical gaps.

- [All pair rows](../evidence/IJSLM/13/atlas-pairs.jsonl)
- [Counts, exact R0/R1-strict joins and run pins](../evidence/IJSLM/13/atlas-summary.json)

The subsequent targeted replay recovered 16 historical arrays by exact digest. See the [Off-mode analysis](IJSLM_13_OFF_MODE_RESIDUAL_ANALYSIS.md) for their individual deltas and remaining coverage.
