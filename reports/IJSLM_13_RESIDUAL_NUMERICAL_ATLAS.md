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

The initial offline replay was limited by the discarded arrays. Subsequent scoped physical runs recovered the exact historical repeat arrays for all 96 Off failures by matching each archived digest. Full historical Off failure detail is now **PASS**.

- [All pair rows](../evidence/IJSLM/13/atlas-pairs.jsonl)
- [Counts, exact R0/R1-strict joins and run pins](../evidence/IJSLM/13/atlas-summary.json)

The expanded [machine-readable backfill](../evidence/IJSLM/13/off-expanded-results.json) reports the recovered arrays and per-token-position ranks, margins, delta distributions and top-1 decisions for every failed Off pair. All 96 exceed 1e-5. In each runtime 40/48 change at least one top-k rank or membership, and 0/48 change top-1 or the generated token sequence. Application semantics remain unmeasured.
