# FIN01-10 Independent Oracle Contract

The oracle decides truth. If the oracle can be influenced by the candidate, every downstream
number is meaningless.

## Separation

- Oracle A: an independent implementation of the reference accounting rules, written from the
  frozen policy pack, not importing the production DFE.
- Oracle B: an independent recalculation from source facts — a second implementation, or a
  reviewed manual computation.
- The candidate, the renderer and the DFE **never** contribute expected values.

## Binding requirements

1. Expected values are derived from the frozen economic event ledger, not from rendered documents.
2. Every expected value names its rule id, source facts and rounding.
3. Oracle code and expected outputs are hashed and frozen before any candidate run.
4. Disagreement between A and B quarantines the case; it is not resolved by preferring either.
5. Mutation cases derive expected disposition from the mutation family, not by re-running a parser.

## Prohibited

- importing production DFE results, candidate answers or renderer output as truth;
- editing expected values after seeing candidate results;
- adding a case after observing a failure in order to change the denominator;
- using the same code path for oracle and candidate.

## Verification of the verifier

Planted correct and planted incorrect outputs must be scored correctly before any qualification
run. That check has not been performed yet; it is a FIN03 deliverable.
