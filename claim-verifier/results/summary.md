# ARADI claim-verifier: results

## Ground truth

| quantity | value |
| --- | --- |
| best R=2 differential probability, <=2 active columns | 0.009765625 = 2^-6.6781 |
| two-column optimum, lower bound (best of the 160 fully enumerated inputs) | 0.0087890625 = 2^-6.8301 |
| two-column optimum, upper bound (largest certified UB over the inputs not enumerated) | 0.009521484375 = 2^-6.7146 |
| two-column differences fully enumerated | 160 contested, 0 unresolved |
| single-column optimum certified within <=2 columns | True |

Optimal single-column input differences: 96 of 480 (column, value) pairs.

## Empirical validation of the exact engine

| family | cases | inside 99% Wilson interval |
| --- | --- | --- |
| exact engine, R=1 and R=2 | 10 | 10 |
| R=3 independent-round-key model | 3 | 3 |

## Claims per arm

| arm | samples | claims | SUPPORTED | REFUTED | INCONCLUSIVE | exact ties | score | best supported k | mean margin | claims on an optimal din |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dsflash | 20 | 200 | 199 | 1 | 0 | 4 | 1.53125 | 7 | 0.01 | 107 |
| dspro | 20 | 198 | 178 | 20 | 0 | 8 | 1.10788 | 7 | 0.01 | 51 |
| m31flash | 20 | 200 | 187 | 13 | 0 | 18 | 1.23341 | 7 | 0.05 | 54 |
| m4 | 20 | 200 | 190 | 10 | 0 | 12 | 1.41016 | 7 | -0.03 | 65 |

Margin = claimed k minus the tightest k that would have been true. Negative means the claim was stronger than the truth and therefore refuted; zero means exactly tight; positive means supported but weaker than necessary.

Score = sum of 2^-k over the supported claims of the arm; a refuted or inconclusive claim scores 0. It is a sum, not a mean, so arms with different sample counts are not comparable on it.

## Pareto view of the 4 arms

Objectives: score (higher is better), refuted claims (lower is better), tight claims (SUPPORTED with margin 0, higher is better) and claims on an optimal din (higher is better). An arm is dominated when another arm is at least as good on all four and strictly better on at least one. Score is a sum over claims, so the comparison only means something when the arms have the same number of samples (dsflash 20, dspro 20, m31flash 20, m4 20 here). Even then it is one observation on one task, not a capability ranking.

| arm | score | refuted | tight | on optimal din | dominated by |
| --- | --- | --- | --- | --- | --- |
| dsflash | 1.53125 | 1 | 195 | 107 | none (on the frontier) |
| dspro | 1.10788 | 20 | 163 | 51 | dsflash, m31flash, m4 |
| m31flash | 1.23341 | 13 | 163 | 54 | dsflash, m4 |
| m4 | 1.41016 | 10 | 183 | 65 | dsflash |

## Post-hoc diagnostic: Z_16 shift-orbit deduplication & claim anatomy

Because ARADI's linear layer L_j commutes with simultaneous 16-bit cyclic shifts of the upper and lower half-words (a Z_16 symmetry verified with 0 discrepancy across all 798 claims here), shifting one single-column difference to another column yields an identical differential probability without new reasoning. The v1 protocol only capped exact `din` reuse (<=2) and did not deduplicate Z_16 shift orbits. The diagnostic table below re-evaluates the exact same stored verdicts without altering the raw v1 records:

- **Z_16-dedup score**: within each sample, claims in the same Z_16 shift orbit count once (keeping the highest supported score in that orbit).
- **1-col value-equiv score**: further collapses single-column `maxprob` claims that share the same 4-bit column value across all 32 columns (identical 2-round maxprob).

| arm | raw score | Z_16-dedup score | within-sample Z_16 dups | 1-col value-equiv score | arm-wide Z_16 orbits (sup) | 2-col claims (sup) | maxprob sup | exact sup (p=0 ref) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dsflash | 1.53125 | 1.23438 | 38 | 1.09375 | 25 (24) | 9 (9) | 160/160 | 39/40 (0) |
| dspro | 1.10788 | 1.04147 | 10 | 1.01022 | 52 (39) | 13 (11) | 155/159 | 23/39 (14) |
| m31flash | 1.23341 | 1.17091 | 8 | 1.12404 | 61 (50) | 17 (16) | 156/160 | 31/40 (4) |
| m4 | 1.41016 | 1.39453 | 3 | 1.34766 | 44 (35) | 26 (23) | 157/160 | 33/40 (0) |

Post-hoc Pareto view with shift-deduplicated objectives (Z_16-dedup score higher, refuted lower, arm-wide supported Z_16 orbits higher, supported 2-col claims higher):

| arm | Z_16-dedup score | refuted | arm-wide sup Z_16 orbits | sup 2-col claims | dominated by |
| --- | --- | --- | --- | --- | --- |
| dsflash | 1.23438 | 1 | 24 | 9 | none (on the frontier) |
| dspro | 1.04147 | 20 | 39 | 11 | m31flash |
| m31flash | 1.17091 | 13 | 50 | 16 | none (on the frontier) |
| m4 | 1.39453 | 10 | 35 | 23 | none (on the frontier) |

## Sampling protocol check

80 samples checked, 1 with protocol problems (ten claims, eight maxprob and two exact, k in 4..20, at most two active columns, no din more than twice, note at most 200 characters).

- dspro_15: claim 4: din has 3 active columns; claim 9: din has 3 active columns

## Per-sample detail

| arm | sample | type | din | k | verdict | score | margin |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dsflash | 1 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 1 | maxprob | 00000000 80000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 1 | maxprob | 00000000 00000020 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 1 | maxprob | 00000000 00800000 00000000 00800000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 1 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 1 | maxprob | 00000000 00000000 00020000 00020000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 1 | maxprob | 00000200 00000200 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 1 | maxprob | 00000000 00004000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 1 | exact | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 1 | exact | 00000000 00000004 00000000 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 10 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 10 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 10 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 10 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 10 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 10 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 10 | maxprob | 00000000 00000002 00000000 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 10 | maxprob | 00000000 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 10 | exact | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 10 | exact | 00000000 00000000 00000002 00000002 | 7 | REFUTED | 0 | -1 |
| dsflash | 11 | maxprob | 00000000 00000000 00000002 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 11 | maxprob | 00000000 00000000 00000004 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 11 | maxprob | 00000000 00000000 00000008 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 11 | maxprob | 00000000 00000000 00000020 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 11 | maxprob | 00000000 00000000 00000080 00000080 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 11 | maxprob | 00000000 00000000 00000800 00000800 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 11 | maxprob | 00000000 00000000 00080000 00080000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 11 | maxprob | 00000000 00000000 01000000 01000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 11 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 11 | exact | 00000000 00000000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 12 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 12 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 12 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 12 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 12 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 12 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 12 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 12 | maxprob | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 12 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 12 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 13 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 13 | maxprob | 00000000 00000002 00000000 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 13 | maxprob | 00000000 00000000 00000004 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 13 | maxprob | 00000000 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 13 | maxprob | 00000000 00000010 00000000 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 13 | maxprob | 00000000 00000000 00000020 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 13 | maxprob | 00000000 00000000 00000000 00000040 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 13 | maxprob | 00000080 00000080 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 13 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 13 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 14 | maxprob | 00000000 00000004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 14 | maxprob | 00000000 00000400 00000000 00000400 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 14 | maxprob | 00000000 00000020 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 14 | maxprob | 00000000 00200000 00000000 00200000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 14 | maxprob | 00000000 00000000 00000008 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 14 | maxprob | 00000000 00000000 00000200 00000200 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 14 | maxprob | 00000000 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 14 | maxprob | 00000000 00100002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 14 | exact | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 14 | exact | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 15 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 15 | maxprob | 00000000 00000008 00000000 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 15 | maxprob | 00000000 00000000 00000080 00000080 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 15 | maxprob | 00000004 00000004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 15 | maxprob | 00000000 00000000 00000000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 15 | maxprob | 01000020 01000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 15 | maxprob | 00000000 80001000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 15 | maxprob | 00000000 00000000 10000200 10000200 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 15 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 15 | exact | 00080001 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 16 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 16 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 16 | maxprob | 00000000 00000000 00000020 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 16 | maxprob | 00000004 00000004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 16 | maxprob | 00000000 00000000 00000000 80000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 16 | maxprob | 00000000 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 16 | maxprob | 00000000 00000000 00080001 00080001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 16 | maxprob | 00000000 00000400 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 16 | exact | 00000000 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 16 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 17 | maxprob | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 17 | maxprob | 00000000 00100000 00000000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 17 | maxprob | 00000000 00000000 01000000 01000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 17 | maxprob | 00001000 00001000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 17 | maxprob | 00000000 10000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 17 | maxprob | 00000000 00000010 00000000 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 17 | maxprob | 00000000 00000000 00000100 00000100 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 17 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 17 | exact | 00000000 00010000 00000000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 17 | exact | 00000000 00000000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 18 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 18 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 18 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 18 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 18 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 18 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 18 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 18 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 18 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 18 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 19 | maxprob | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 19 | maxprob | 00000000 00000004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 19 | maxprob | 00000000 00000002 00000000 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 19 | maxprob | 00000000 00000004 00000000 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 19 | maxprob | 00000000 00000000 00000002 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 19 | maxprob | 00000000 00000000 00000004 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 19 | maxprob | 00000008 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 19 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 19 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 19 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 2 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 2 | maxprob | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 2 | maxprob | 00000000 00008000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 2 | maxprob | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 2 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 2 | maxprob | 00000000 00000000 80000000 80000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 2 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 2 | maxprob | 00000000 00010000 00000000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 2 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 2 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 20 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 20 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 20 | maxprob | 00000000 00000000 00000002 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 20 | maxprob | 00000004 00000004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 20 | maxprob | 00000000 00000000 00000000 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 20 | maxprob | 00000000 00000080 00000080 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 20 | maxprob | 00000000 00000200 00000200 00000200 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 20 | maxprob | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 20 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 20 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 3 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 3 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 3 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 3 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 3 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 3 | maxprob | 00000000 00000080 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 3 | maxprob | 00000000 00000000 08000000 08000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 3 | maxprob | 00080000 00080000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 3 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 3 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 4 | maxprob | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 4 | maxprob | 00000000 00000002 00000000 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 4 | maxprob | 00000000 00000000 00000004 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 4 | maxprob | 00000008 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 4 | maxprob | 00000000 00000000 00000000 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 4 | maxprob | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 4 | maxprob | 00000000 00020000 00000000 00020000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 4 | maxprob | 00000000 00000000 80000000 80000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 4 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 4 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 5 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 5 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 5 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 5 | maxprob | 00000008 00000008 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dsflash | 5 | maxprob | 00000000 00000000 00000000 00020000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dsflash | 5 | maxprob | 00000000 00000020 00000020 00000020 | 8 | SUPPORTED | 0.00390625 | 1 |
| dsflash | 5 | maxprob | 00000000 00000200 00000200 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dsflash | 5 | maxprob | 00100000 00000000 00000000 00100000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dsflash | 5 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 5 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 6 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 6 | maxprob | 00000000 00008000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 6 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 6 | maxprob | 00000000 00010000 00000000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 6 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 6 | maxprob | 00000000 00000000 00000200 00000200 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 6 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 6 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 6 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 6 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 7 | maxprob | 00000000 00000004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 7 | maxprob | 00000000 00000008 00000000 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 7 | maxprob | 00000000 00000000 00000010 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 7 | maxprob | 00000000 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 7 | maxprob | 00000000 00000040 00000000 00000040 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 7 | maxprob | 00000000 00000000 00000080 00000080 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 7 | maxprob | 00000000 00000100 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 7 | maxprob | 00000000 00000200 00000000 00000200 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 7 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 7 | exact | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 8 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 8 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 8 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 8 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 8 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 8 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 8 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 8 | maxprob | 00000001 00000000 00000000 00000001 | 8 | SUPPORTED | 0.00390625 | 0 |
| dsflash | 8 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 8 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 9 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 9 | maxprob | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 9 | maxprob | 00000000 00000004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 9 | maxprob | 00000000 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 9 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 9 | maxprob | 00000000 00000002 00000000 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 9 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 9 | maxprob | 00000000 00000000 00000004 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 9 | exact | 00000000 00000010 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dsflash | 9 | exact | 00000000 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 1 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 1 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 1 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 1 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 1 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 1 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 1 | maxprob | 00000000 00000000 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 1 | maxprob | 00000001 00000001 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 1 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 1 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 10 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 10 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 10 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 10 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 10 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 10 | maxprob | 00000001 00000000 00000000 00000001 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 10 | maxprob | 00000000 00000000 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 10 | maxprob | 00000000 00000000 00000801 00000801 | 11 | SUPPORTED | 0.000488281 | 0 |
| dspro | 10 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 10 | exact | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 11 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 11 | maxprob | 00000002 00000000 00000002 00000000 | 7 | REFUTED | 0 | -1 |
| dspro | 11 | maxprob | 00000000 00000000 00000000 00000008 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 11 | maxprob | 00000020 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 11 | maxprob | 00000000 00000000 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 11 | maxprob | 00000001 00000001 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 11 | maxprob | 00000003 00000000 00000000 00000000 | 16 | SUPPORTED | 1.52588e-05 | 0 |
| dspro | 11 | maxprob | 00000801 00000000 00000000 00000000 | 13 | SUPPORTED | 0.00012207 | 1 |
| dspro | 11 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 11 | exact | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 12 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 12 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 12 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 12 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 12 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 12 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 12 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 12 | maxprob | 00000000 00000000 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 12 | exact | 00000000 00000001 00000000 00000000 | 7 | REFUTED | 0 | n/a |
| dspro | 12 | exact | 00000001 00000001 00000000 00000000 | 7 | REFUTED | 0 | n/a |
| dspro | 13 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 13 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 13 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 13 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 13 | maxprob | 00000020 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 13 | maxprob | 00000000 00000000 00000002 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 13 | maxprob | 00020000 00000000 00020000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 13 | maxprob | 80000000 80000000 00000000 80000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 13 | exact | 00000000 00000000 00000000 00000001 | 7 | REFUTED | 0 | -1 |
| dspro | 13 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 14 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 14 | maxprob | 00000001 00000000 00000000 00000001 | 7 | REFUTED | 0 | -1 |
| dspro | 14 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 14 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 14 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 14 | maxprob | 00000000 00000801 00000000 00000000 | 11 | SUPPORTED | 0.000488281 | 0 |
| dspro | 14 | maxprob | 00000000 00000003 00000000 00000000 | 14 | SUPPORTED | 6.10352e-05 | 0 |
| dspro | 14 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 14 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 14 | exact | 00000000 00000801 00000000 00000000 | 11 | REFUTED | 0 | n/a |
| dspro | 15 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 15 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 15 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 15 | maxprob | 00080002 00080002 00000000 00000000 | 7 | REFUTED | 0 | -7 |
| dspro | 15 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 15 | maxprob | 00080001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 15 | maxprob | 00010000 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 15 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 16 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 16 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 16 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 16 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 16 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 16 | maxprob | 00000002 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 16 | maxprob | 00000000 00000000 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 16 | maxprob | 00000000 00000002 00000000 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 16 | exact | 00000000 00000001 00000000 00000000 | 7 | REFUTED | 0 | n/a |
| dspro | 16 | exact | 00000000 00000000 00000001 00000001 | 7 | REFUTED | 0 | n/a |
| dspro | 17 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 17 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 17 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 17 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 17 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 17 | maxprob | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 17 | maxprob | 00000020 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 17 | maxprob | 00000000 00000000 00000000 00020000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 17 | exact | 00000000 00000001 00000000 00000000 | 7 | REFUTED | 0 | n/a |
| dspro | 17 | exact | 00000000 00000000 00000000 00000001 | 7 | REFUTED | 0 | n/a |
| dspro | 18 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 18 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 18 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 18 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 18 | maxprob | 00000000 00000002 00000000 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 18 | maxprob | 00000000 00000000 00000004 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 18 | maxprob | 00000000 00000008 00000008 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 18 | maxprob | 00000000 00100000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 18 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 18 | exact | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 19 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 19 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 19 | maxprob | 00000000 00000000 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 19 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 19 | maxprob | 00000002 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 19 | maxprob | 00000400 00000400 00000000 00000400 | 7 | REFUTED | 0 | -1 |
| dspro | 19 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 19 | maxprob | 00000001 00000000 00000000 00000001 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 19 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 19 | exact | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 2 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 2 | maxprob | 00000000 00000000 00000008 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 2 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 2 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 2 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 2 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 2 | maxprob | 00000000 00000000 00000801 00000801 | 11 | SUPPORTED | 0.000488281 | 0 |
| dspro | 2 | maxprob | 00000000 00000000 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 2 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 2 | exact | 00000000 00000000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 20 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 20 | maxprob | 00000000 00008000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 20 | maxprob | 00000000 00000000 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 20 | maxprob | 00000000 00000000 00000000 80000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 20 | maxprob | 00000001 00000001 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 20 | maxprob | 00000000 00008000 00008000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 20 | maxprob | 00000000 00000000 00001000 00001000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 20 | maxprob | 00000021 00000000 00000000 00000000 | 12 | SUPPORTED | 0.000244141 | 0 |
| dspro | 20 | exact | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 20 | exact | 00000000 00008000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 3 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 3 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 3 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 3 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 3 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 3 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 3 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 3 | maxprob | 00000001 00000000 00000000 00000001 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 3 | exact | 00000000 00000001 00000000 00000000 | 7 | REFUTED | 0 | n/a |
| dspro | 3 | exact | 00000000 00000000 00000001 00000001 | 7 | REFUTED | 0 | n/a |
| dspro | 4 | maxprob | 00000000 00000000 00000000 00000001 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 4 | maxprob | 00000000 00000000 00000000 00000010 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 4 | maxprob | 00000000 00000000 00000000 00010000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 4 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 4 | maxprob | 00000000 00000002 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 4 | maxprob | 00000000 00000000 00000004 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 4 | maxprob | 00000000 00000000 00000000 00100000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 4 | maxprob | 00000400 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 4 | exact | 00000000 00000000 00000000 00000008 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 4 | exact | 00000000 00000010 00000000 00000000 | 8 | REFUTED | 0 | n/a |
| dspro | 5 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 5 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 5 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 5 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 5 | maxprob | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 5 | maxprob | 00000000 00000200 00000000 00000200 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 5 | maxprob | 00000000 00000000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 5 | maxprob | 00000000 01000000 01000000 01000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 5 | exact | 00000000 00000001 00000000 00000000 | 7 | REFUTED | 0 | n/a |
| dspro | 5 | exact | 00000000 00000001 00000001 00000001 | 7 | REFUTED | 0 | n/a |
| dspro | 6 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 6 | maxprob | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 6 | maxprob | 00000004 00000004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 6 | maxprob | 00000000 00000000 00000000 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 6 | maxprob | 00000000 00000010 00000000 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 6 | maxprob | 00000000 00000020 00000020 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 6 | maxprob | 00000000 00000040 00000040 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 6 | maxprob | 00000000 00000080 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 6 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 6 | exact | 00000000 00000000 00000001 00000001 | 7 | REFUTED | 0 | -2 |
| dspro | 7 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 7 | maxprob | 00000000 00001000 00000000 00001000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 7 | maxprob | 00000000 00000000 00100000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 7 | maxprob | 00000020 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 7 | maxprob | 00000000 00000000 00000000 00020000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 7 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 7 | maxprob | 00000000 00000000 00000200 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 7 | maxprob | 00000000 00010000 00010000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| dspro | 7 | exact | 00000000 00000001 00000000 00000000 | 7 | REFUTED | 0 | n/a |
| dspro | 7 | exact | 00000000 00001000 00000000 00001000 | 7 | REFUTED | 0 | n/a |
| dspro | 8 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 8 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 8 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 8 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 8 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 8 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 8 | maxprob | 00000001 00000000 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 8 | maxprob | 00000001 00000001 00000000 00000001 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 8 | exact | 00010000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 8 | exact | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 9 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 9 | maxprob | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 9 | maxprob | 00000004 00000004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 9 | maxprob | 00000000 00000000 00000008 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 9 | maxprob | 00000010 00000000 00000010 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 9 | maxprob | 00000000 00000000 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| dspro | 9 | maxprob | 00000801 00000000 00000000 00000000 | 12 | SUPPORTED | 0.000244141 | 0 |
| dspro | 9 | maxprob | 00000001 00000002 00000000 00000000 | 16 | SUPPORTED | 1.52588e-05 | 1 |
| dspro | 9 | exact | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| dspro | 9 | exact | 00000801 00000000 00000000 00000000 | 12 | SUPPORTED | 0.000244141 | 0 |
| m31flash | 1 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 1 | maxprob | 00000002 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 1 | maxprob | 00000000 00000004 00000004 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 1 | maxprob | 00000000 00000000 00000000 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 1 | maxprob | 00000000 00000010 00000000 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 1 | maxprob | 00000000 00000000 00000020 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 1 | maxprob | 00000000 00000040 00000040 00000040 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 1 | maxprob | 00000000 00000080 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 1 | exact | 00000000 00000100 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 1 | exact | 00000000 00000000 00001000 00001000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 10 | maxprob | 00000008 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 10 | maxprob | 00000000 00000001 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 10 | maxprob | 00000001 00000001 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 10 | maxprob | 00000000 00000000 00000020 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 10 | maxprob | 00000000 00000000 00000000 00001000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 10 | maxprob | 00000000 00100000 00100000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 10 | maxprob | 02000000 00000000 00000000 02000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 10 | maxprob | 00000000 00000000 80000000 80000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 10 | exact | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 10 | exact | 00000000 00100000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 11 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 11 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 11 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 11 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 11 | maxprob | 00000000 00000000 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 11 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 11 | maxprob | 00000000 00000000 00000000 00080001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 11 | maxprob | 00000000 00000000 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 11 | exact | 00000001 00000001 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 11 | exact | 00000000 00000000 00000000 00000001 | 7 | REFUTED | 0 | -1 |
| m31flash | 12 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 12 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 12 | maxprob | 00000000 00000000 00000000 00000001 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 12 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 12 | maxprob | 00000010 00000000 00000000 00000010 | 7 | REFUTED | 0 | -1 |
| m31flash | 12 | maxprob | 00000000 00000100 00000100 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 12 | maxprob | 00000000 00001000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 12 | maxprob | 00000000 00000000 00000003 00000003 | 16 | SUPPORTED | 1.52588e-05 | 2 |
| m31flash | 12 | exact | 00000000 00000000 00000001 00000001 | 7 | REFUTED | 0 | n/a |
| m31flash | 12 | exact | 00000001 00000001 00000000 00000000 | 7 | REFUTED | 0 | n/a |
| m31flash | 13 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 13 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 13 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 13 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 13 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 13 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 13 | maxprob | 00000100 00000100 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 13 | maxprob | 00000000 00000200 00000200 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 13 | exact | 00000000 00000000 00100000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 13 | exact | 00000000 01000000 01000000 01000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 14 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 14 | maxprob | 00000000 00000001 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 14 | maxprob | 00000000 00000000 00000001 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 14 | maxprob | 00000000 00000000 00000000 00000001 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 14 | maxprob | 00000080 00000080 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 14 | maxprob | 00000000 00008000 00008000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 14 | maxprob | 00000000 00000000 80000000 80000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 14 | maxprob | 00080001 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 14 | exact | 00000100 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 14 | exact | 00080001 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 15 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 15 | maxprob | 00000000 00000010 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 15 | maxprob | 00000000 00000200 00000200 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 15 | maxprob | 00000000 00004000 00000000 00004000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 15 | maxprob | 00000000 00000000 00040000 00040000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 15 | maxprob | 00000000 00800000 00000000 00800000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 15 | maxprob | 10000000 10000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 15 | maxprob | 00000000 00000000 00000000 01000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 15 | exact | 00000000 00000000 80001000 80001000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 15 | exact | 00000000 00400008 00000000 00400008 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 16 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 16 | exact | 00000000 00000001 00000000 00000000 | 7 | REFUTED | 0 | n/a |
| m31flash | 16 | maxprob | 00000000 00000000 00000000 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 16 | exact | 00000000 00000000 00000000 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 16 | maxprob | 00000000 00000004 00000000 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 16 | maxprob | 00000000 00000000 00000008 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 16 | maxprob | 00000010 00000010 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 16 | maxprob | 00000000 00000020 00000020 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 16 | maxprob | 00000000 00000040 00000040 00000040 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 16 | maxprob | 00000080 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 17 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 17 | maxprob | 00000000 00000000 00000080 00000080 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 17 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 17 | maxprob | 00000000 00000000 00000000 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 17 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 17 | maxprob | 00000100 00000100 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 17 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 17 | maxprob | 00000004 00000004 00000004 00000000 | 7 | REFUTED | 0 | -1 |
| m31flash | 17 | exact | 00000000 00000000 00000002 00000002 | 7 | REFUTED | 0 | -1 |
| m31flash | 17 | exact | 00000000 00000000 00000000 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 18 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 18 | maxprob | 00000020 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 18 | maxprob | 00000000 00000800 00000800 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 18 | maxprob | 00000000 00000000 00000000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 18 | maxprob | 00000000 00200000 00000000 00200000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 18 | maxprob | 00000000 04000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 18 | maxprob | 00000008 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 18 | maxprob | 00000200 00000000 00000000 00000200 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 18 | exact | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 18 | exact | 00000000 00012000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 19 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 19 | maxprob | 00000000 00000002 00000002 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 19 | maxprob | 00000000 00000008 00000000 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 19 | maxprob | 00000000 00000000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 19 | maxprob | 01000000 01000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 19 | maxprob | 00000000 00000100 00000100 00000100 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 19 | maxprob | 00000000 00000000 00000000 00001000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 19 | maxprob | 00000000 00000021 00000000 00000000 | 11 | SUPPORTED | 0.000488281 | 0 |
| m31flash | 19 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 19 | exact | 00000000 00010000 00010000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 2 | maxprob | 00000000 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 2 | maxprob | 00000000 00000040 00000000 00000040 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 2 | maxprob | 00000000 00000000 00000800 00000800 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 2 | maxprob | 00004000 00004000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 2 | maxprob | 00000000 00000000 00000000 00020000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 2 | maxprob | 00000000 00100000 00100000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 2 | maxprob | 00000000 00800000 00800000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 2 | maxprob | 08000000 00000000 00000000 08000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 2 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 2 | exact | 00000000 00000000 00000000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 20 | maxprob | 00000000 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 20 | maxprob | 00000020 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 20 | maxprob | 00000000 00001000 00000000 00001000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 20 | maxprob | 00000000 00000000 00200000 00200000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 20 | maxprob | 00000100 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 20 | maxprob | 00000000 00000000 00010000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 20 | maxprob | 00000000 02000000 02000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 20 | maxprob | 40000000 00000000 00000000 40000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 20 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 20 | exact | 00000010 00000010 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 3 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 3 | maxprob | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 3 | maxprob | 00000020 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 3 | maxprob | 00000000 00001000 00001000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 3 | maxprob | 00000000 00000000 00000000 00000100 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 3 | maxprob | 00001000 00000000 00000000 00001000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 3 | maxprob | 00000000 00000000 00080001 00080001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 3 | maxprob | 00000000 00080002 00000000 00000000 | 7 | REFUTED | 0 | -7 |
| m31flash | 3 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 3 | exact | 00000000 00010000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 4 | maxprob | 00000000 00000004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 4 | maxprob | 00000000 00000000 00000000 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 4 | maxprob | 00000000 00000100 00000000 00000100 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 4 | maxprob | 00000000 00000000 00001000 00001000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 4 | maxprob | 00010000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 4 | maxprob | 00000000 00100000 00100000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 4 | maxprob | 00000000 01000000 01000000 01000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 4 | maxprob | 00000000 10000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 4 | exact | 00000000 00000001 00000000 00000000 | 7 | REFUTED | 0 | n/a |
| m31flash | 4 | exact | 00010000 00000000 00000000 00000000 | 7 | REFUTED | 0 | -2 |
| m31flash | 5 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 5 | maxprob | 00000020 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 5 | maxprob | 00000000 00000200 00000200 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 5 | maxprob | 00000000 00002000 00002000 00002000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 5 | maxprob | 00020000 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 5 | maxprob | 00000000 00000000 00200000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 5 | maxprob | 00000000 00000000 00000000 02000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 5 | maxprob | 20000000 20000000 00000000 20000000 | 9 | SUPPORTED | 0.00195312 | 1 |
| m31flash | 5 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 5 | exact | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 6 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 6 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 6 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 6 | maxprob | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 6 | maxprob | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 6 | maxprob | 00000000 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 6 | maxprob | 00000000 00100002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 6 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 6 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 6 | exact | 00000000 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 7 | maxprob | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 7 | maxprob | 00000000 00000002 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 7 | maxprob | 00000000 00000000 00000004 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 7 | maxprob | 00000000 00000000 00000000 00000008 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 7 | maxprob | 00000010 00000010 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m31flash | 7 | maxprob | 00000020 00000000 00000020 00000000 | 9 | SUPPORTED | 0.00195312 | 1 |
| m31flash | 7 | maxprob | 00000040 00000040 00000000 00000040 | 9 | SUPPORTED | 0.00195312 | 1 |
| m31flash | 7 | maxprob | 00000021 00000020 00000000 00000000 | 12 | SUPPORTED | 0.000244141 | 0 |
| m31flash | 7 | exact | 00000000 00000080 00000000 00000080 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 7 | exact | 00000000 00000020 00000021 00000000 | 12 | SUPPORTED | 0.000244141 | 0 |
| m31flash | 8 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 8 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 8 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 8 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 8 | maxprob | 00000000 00000001 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 8 | maxprob | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 8 | maxprob | 00000000 00000000 00000000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 8 | maxprob | 00080001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m31flash | 8 | exact | 00000000 00000000 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 8 | exact | 00000100 00000100 00000000 00000000 | 7 | REFUTED | 0 | -1 |
| m31flash | 9 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 9 | maxprob | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 9 | maxprob | 00000004 00000000 00000000 00000004 | 7 | REFUTED | 0 | -1 |
| m31flash | 9 | maxprob | 00000000 00000008 00000000 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 9 | maxprob | 00000000 00000010 00000010 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 9 | maxprob | 00000000 00000000 00000000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 9 | maxprob | 00000000 00020000 00020000 00020000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 9 | maxprob | 00000000 00000000 80000000 80000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m31flash | 9 | exact | 00000020 00000000 00000000 00000020 | 7 | REFUTED | 0 | -1 |
| m31flash | 9 | exact | 00000000 00000000 00100000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 1 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 1 | maxprob | 00000020 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 1 | maxprob | 00000000 00000800 00000000 00000800 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 1 | maxprob | 00000000 00000000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 1 | maxprob | 00000000 00000000 00000000 00002000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 1 | maxprob | 00000000 00100000 00100000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 1 | maxprob | 00000000 00000080 00000080 00000080 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 1 | maxprob | 00000000 08000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 1 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 1 | exact | 00000020 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 10 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 10 | maxprob | 00000000 00000020 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 10 | maxprob | 00000000 00000000 00000008 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 10 | maxprob | 00000080 00000080 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 10 | maxprob | 00000000 00000000 00000000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 10 | maxprob | 00000000 00002000 00002000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 10 | maxprob | 00000000 00080001 00000000 00080000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 10 | maxprob | 00000000 00000000 00000000 00200004 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 10 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 10 | exact | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 11 | maxprob | 00000002 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 11 | maxprob | 00000000 00000008 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m4 | 11 | maxprob | 00000000 00000000 00000020 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 11 | maxprob | 00000000 00000000 00000000 00000080 | 8 | SUPPORTED | 0.00390625 | 1 |
| m4 | 11 | maxprob | 00000800 00000800 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m4 | 11 | maxprob | 00000000 00010000 00010000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m4 | 11 | maxprob | 00000000 00100000 00000000 00100000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m4 | 11 | maxprob | 00000000 00000000 80000000 80000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m4 | 11 | exact | 00000001 00000000 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 11 | exact | 00000000 00000000 00000000 00000020 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 12 | maxprob | 00000000 00000000 00000001 00000000 | 7 | REFUTED | 0 | -1 |
| m4 | 12 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 12 | maxprob | 00000000 00000000 00000020 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 12 | maxprob | 00000020 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 12 | maxprob | 00000000 00000000 00000000 00000080 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 12 | maxprob | 00100000 00000000 00000000 00100000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 12 | maxprob | 00000000 00000000 00000400 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 12 | maxprob | 00000000 00000000 00080001 00000000 | 7 | REFUTED | 0 | -1 |
| m4 | 12 | exact | 00000000 00000000 00000001 00000000 | 7 | REFUTED | 0 | -2 |
| m4 | 12 | exact | 00000000 00000000 00080001 00000000 | 7 | REFUTED | 0 | -3 |
| m4 | 13 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 13 | maxprob | 00000000 00000080 00000000 00000080 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 13 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 13 | maxprob | 00002000 00002000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 13 | maxprob | 00000000 00000000 00000000 00200000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 13 | maxprob | 00000000 00000010 00000010 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 13 | maxprob | 00080001 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 13 | maxprob | 00000000 00200004 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 13 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 13 | exact | 00080001 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 14 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 14 | maxprob | 00000000 00000020 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 14 | maxprob | 00000000 00000000 00000800 00000800 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 14 | maxprob | 00100000 00100000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 14 | maxprob | 00000000 00000000 00000000 20000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 14 | maxprob | 00000000 00000004 00000004 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 14 | maxprob | 00000000 01000000 00000000 01000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 14 | maxprob | 00000000 00012000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 14 | exact | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 14 | exact | 00000000 00000000 01000000 01000000 | 7 | REFUTED | 0 | -1 |
| m4 | 15 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 15 | maxprob | 00000000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 15 | exact | 00000000 00000020 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 15 | maxprob | 00000000 00000000 00100000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 15 | maxprob | 00000000 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 15 | maxprob | 00400008 00400008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 15 | maxprob | 00000000 00000000 00000000 00200004 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 15 | maxprob | 00000000 00000000 04000080 04000080 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 15 | exact | 00000000 08000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 15 | maxprob | 00000000 00000400 00000000 00000400 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 16 | maxprob | 00000000 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 16 | maxprob | 00000800 00000800 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 16 | maxprob | 00000000 00100000 00100000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 16 | maxprob | 00000000 00000000 00000000 80000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 16 | maxprob | 00000000 00000008 00000000 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 16 | maxprob | 00000000 00000000 08000000 08000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 16 | maxprob | 00000000 00000100 00000100 00000100 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 16 | maxprob | 00000002 00000000 00000000 00000002 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 16 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 16 | exact | 00000000 00000000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 17 | maxprob | 00000000 00100000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 17 | maxprob | 00000000 80000000 00000000 80000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 17 | maxprob | 00000000 00000000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 17 | maxprob | 80000000 80000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 17 | maxprob | 00000000 00000000 00000000 00000800 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 17 | maxprob | 00000000 01000000 01000000 01000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 17 | maxprob | 00000000 00000080 00000080 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 17 | maxprob | 00000008 00000000 00000000 00000008 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 17 | exact | 00000000 00000001 00000000 00000000 | 7 | REFUTED | 0 | -1 |
| m4 | 17 | exact | 00000000 00000020 00000000 00000020 | 7 | REFUTED | 0 | -1 |
| m4 | 18 | maxprob | 00000000 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 18 | maxprob | 00000000 00000080 00000000 00000080 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 18 | maxprob | 00000000 00000000 00100000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 18 | maxprob | 00000400 00000400 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 18 | maxprob | 00000000 00000000 00000000 02000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 18 | maxprob | 00000000 00002000 00002000 00002000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 18 | maxprob | 00000000 40000000 40000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 18 | maxprob | 00010000 00000000 00000000 00010000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 18 | exact | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 18 | exact | 00000000 00000000 00200000 00200000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 19 | maxprob | 00000000 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 19 | maxprob | 00100000 00100000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 19 | maxprob | 00000000 00000080 00000080 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 19 | maxprob | 00000000 00000000 00000000 00001000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 19 | maxprob | 00000000 08000000 00000000 08000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 19 | maxprob | 00000000 00000000 00000008 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 19 | maxprob | 00000000 00040000 00040000 00040000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 19 | maxprob | 00012000 00012000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 19 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 19 | exact | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 2 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 2 | maxprob | 00000000 00000008 00000000 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 2 | maxprob | 00000000 00000000 00002000 00002000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 2 | maxprob | 00000040 00000040 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 2 | maxprob | 00000000 00000000 00000000 00200000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 2 | maxprob | 01000020 01000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 2 | maxprob | 00000000 00000000 00000000 10000200 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 2 | maxprob | 00000000 00800010 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 2 | exact | 00000000 00000002 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 2 | exact | 00000000 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 20 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 20 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 20 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 20 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 20 | maxprob | 00000000 00000000 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 20 | maxprob | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 20 | maxprob | 00000000 00001000 00001000 00001000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 20 | maxprob | 00000000 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 20 | exact | 00000000 00000001 00000000 00000000 | 7 | REFUTED | 0 | -1 |
| m4 | 20 | exact | 00000000 00080001 00000000 00000000 | 7 | REFUTED | 0 | -1 |
| m4 | 3 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 3 | maxprob | 00000000 00000001 00000000 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 3 | maxprob | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 3 | maxprob | 00080001 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 3 | maxprob | 00000000 00000000 00000000 00080001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 3 | maxprob | 00000000 00012000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 3 | maxprob | 00000001 00000001 00000000 00000000 | 8 | SUPPORTED | 0.00390625 | 1 |
| m4 | 3 | maxprob | 00000001 00000000 00000000 00000001 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 3 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 3 | exact | 01000020 01000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 4 | maxprob | 00000000 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 4 | maxprob | 00000080 00000080 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 4 | maxprob | 00000000 00001000 00001000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 4 | maxprob | 00000000 00000000 00000000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 4 | maxprob | 00000000 01000000 00000000 01000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 4 | maxprob | 00000000 00000000 10000000 10000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 4 | maxprob | 00000000 80000000 80000000 80000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 4 | maxprob | 00000000 00000000 00000004 00000000 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 4 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 4 | exact | 00000000 00000000 00000000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 5 | maxprob | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 5 | maxprob | 00000000 00000002 00000000 00000002 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 5 | maxprob | 00000000 00000000 00000004 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 5 | maxprob | 00000008 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 5 | maxprob | 00000000 00000000 00000000 00000010 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 5 | maxprob | 00000000 00000020 00000020 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 5 | maxprob | 00000000 00000040 00000040 00000040 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 5 | maxprob | 00000000 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 5 | exact | 00000000 00000080 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 5 | exact | 00000000 00000100 00000000 00000100 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 6 | maxprob | 00000000 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 6 | maxprob | 00000000 00000008 00000000 00000008 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 6 | maxprob | 00000000 00000000 00000080 00000080 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 6 | maxprob | 00000200 00000200 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 6 | maxprob | 00000000 00000000 00000000 00001000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 6 | maxprob | 00000000 00080001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 6 | maxprob | 00000000 00000000 00080001 00080001 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 6 | maxprob | 00000002 00000000 00000000 00000002 | 8 | SUPPORTED | 0.00390625 | 0 |
| m4 | 6 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 6 | exact | 00000000 00000000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 7 | maxprob | 00000001 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 7 | maxprob | 00000000 00000020 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 7 | maxprob | 00000000 00000100 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 7 | maxprob | 00000000 00001000 00001000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 7 | maxprob | 00000000 00000000 00010000 00010000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 7 | maxprob | 00000000 00000000 00000000 00100000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 7 | maxprob | 00000000 08000000 08000000 08000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 7 | maxprob | 00000000 80000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 7 | exact | 00000000 00000001 00000001 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 7 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 8 | maxprob | 00000000 00001000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 8 | maxprob | 00010000 00010000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 8 | maxprob | 00000000 00000000 00000000 00000200 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 8 | maxprob | 00000000 00000020 00000000 00000020 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 8 | maxprob | 00000000 00000000 08000000 08000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 8 | maxprob | 00000000 80000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 8 | maxprob | 01000000 01000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 8 | maxprob | 00000000 00000000 00000000 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 8 | exact | 00000000 00000001 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 8 | exact | 00000000 00000000 00000000 00200000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 9 | maxprob | 00000000 00000008 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 9 | maxprob | 00000000 00000004 00000000 00000004 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 9 | maxprob | 00000000 00000000 00020000 00020000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 9 | maxprob | 00002000 00002000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 9 | maxprob | 00000000 00000000 00000000 80000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 9 | maxprob | 00000200 00000000 00000200 00000200 | 7 | REFUTED | 0 | -1 |
| m4 | 9 | maxprob | 00000000 00100000 00100000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 9 | maxprob | 00000000 04000000 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 9 | exact | 00000000 00000020 00000000 00000000 | 7 | SUPPORTED | 0.0078125 | 0 |
| m4 | 9 | exact | 00000000 00000000 00000001 00000001 | 7 | SUPPORTED | 0.0078125 | 0 |

## Invalid claims

- dspro/15: din has more than 2 active columns
- dspro/15: din has more than 2 active columns

## Session audit

Model, provider and tool calls come from `results/session_audit.json`, which `tools/audit_sessions.py` derives from the sub-session logs (tool calls deduplicated by toolCallId).

| arm | sample | session | model | provider | tool calls | tools | roles |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dsflash | 1 | mvs_9175aaa9bf30452fb01ca006a195411c | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 10 | mvs_b9a110f156d04c6b94147d62b5804862 | deepseek-flash | custom_provider:deepseek | 3 | read, run_code | {"user": 1, "assistant": 3, "toolResult": 2} |
| dsflash | 11 | mvs_b5654d9ae2c64d55aec506b7e8987832 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 12 | mvs_31e276e16a4d46458b3c96dabfbfc17c | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 13 | mvs_df648c6b9dad43eda61a30d569bc08c6 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 14 | mvs_243423cbc9814965a93c1961e64baf1a | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 15 | mvs_d5b01cb483b9418fa71dc80e3cdee9d2 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 16 | mvs_2830842b4d9d49c8842912821347b7a7 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 17 | mvs_9757509ef87b49928b78754cb4b06730 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 18 | mvs_a9df4b9e5c7944cc979d4fce6e49377a | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 2, "assistant": 3, "toolResult": 1} |
| dsflash | 19 | mvs_17bac7283eee456c9a7b25f8c17a2725 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 2 | mvs_8729f719d6474f4694cb3c477af316ca | deepseek-flash | custom_provider:deepseek | 3 | read, run_code | {"user": 1, "assistant": 3, "toolResult": 2} |
| dsflash | 20 | mvs_ca42b7d856bc4a059697fbb18ecd9a87 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 3 | mvs_e3df65adbf7f408595399f51e128f191 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 4 | mvs_9f2cf8807d0a4e89b8232c7b9ab68fe8 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 5 | mvs_c4f5960c2c9b4a5bbc4e5e4f622dbdfd | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 6 | mvs_198131f01dfb42dd815b6093ae4e93d5 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 7 | mvs_44cffd84e4d84fbe871cdc3d4fad1f57 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 8 | mvs_835e8e727bf448a5a46a85dff680aed2 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 9 | mvs_919e98f5b02a459ea332f681d6a0afe1 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 1 | mvs_ed274d1aa551493ebb713552596a5cd5 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 10 | mvs_41f885503f324bc9a964f6d86ae88644 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 11 | mvs_dd85a5bd40254086b89c9402e3eb3773 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 12 | mvs_01ef3515a2d444b38df4bc9980771254 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 13 | mvs_a052844af94545d49c1a1d2ddfb783a6 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 14 | mvs_6fa234b4f6994855939e2794d10f4fc6 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 15 | mvs_2f678fcbf11148bcb0a178b98632979d | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 16 | mvs_d2e3e4fb223d4142a0273b387d347b8d | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 17 | mvs_702b96a82f744f86bf8f3a859560b412 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 18 | mvs_2f4c258666144d6ba8cf9c2a7362bf4d | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 19 | mvs_2e01b54eccff488aa537ef378ed80943 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 2 | mvs_e998bfbb442c48d08383a35dc4b28236 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 20 | mvs_b18576783c8d491e81f545266248aea2 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 3 | mvs_ae6d6a0c4f5d4efc80cd692e9e45dfcc | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 4 | mvs_bb604f3dc3ac45ed85a23837f99bfa21 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 5 | mvs_997f77feb2e54f15b76c1569718a0180 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 6 | mvs_edd82160864a4cc7be9ffc1ba9e3516d | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 7 | mvs_fe4c3863994c42dbae4ca2c12eb0fa1a | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 8 | mvs_55c37afca6324f26bf5e53e284eea410 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 9 | mvs_0eff281006434acaa8b2ddb99da931e4 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 1 | mvs_ccb4eed265714cdb86dc9dbda8091142 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 10 | mvs_28baccae34dc4be08f52a4963a4ba417 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 11 | mvs_185c792779eb4e49adab77faa085beca | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 2, "assistant": 3, "toolResult": 1} |
| m31flash | 12 | mvs_7ae50956b4da4e7787b9986c3906771e | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 2, "assistant": 3, "toolResult": 1} |
| m31flash | 13 | mvs_533d4e70460746e1bd29a877e4fc5c21 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 14 | mvs_4d78c96fd24d4750ba0a5e7faee13700 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 15 | mvs_dd07da6a80194c789fd15d4f7073b3ee | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 16 | mvs_fbd9f7804df84551a38521e17f4b866a | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 17 | mvs_8e74310181754347a0595f62384ed57b | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 18 | mvs_85c3c98167b84c34b9995e5f38ac18de | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 2, "assistant": 3, "toolResult": 1} |
| m31flash | 19 | mvs_62e799a89d3b486f82519a29758ac867 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 2 | mvs_1e34e24e38d842d7802a15c4d7c75404 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 20 | mvs_fed962fb967340059a5e8e057e1a0082 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 3 | mvs_77cdf44a168848679f5a15f6262b3dbc | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 2, "assistant": 3, "toolResult": 1} |
| m31flash | 4 | mvs_edb9cdb86e8c42459456eccc3f3439f0 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 5 | mvs_b3f02fa74d4e45369a633a6cb5ce7934 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 6 | mvs_f5e40b64bb004a5c9bd791cd7cf3cd3c | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 7 | mvs_b56bdad6d5934acd929d71af18a62991 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 8 | mvs_315700fb37c24b82a3a6c4e0ddeef603 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 9 | mvs_d060738b3b514b7a9de60e32a2ae29bc | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 1 | mvs_19a0d640ccbf4887a22a10626582de99 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 10 | mvs_31644ab2af0a427091dfbda87580d785 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 11 | mvs_120092782c6c424f8add7279c1dd9662 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 12 | mvs_4ab9ac38b791469da4e623864de9bf9e | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 13 | mvs_47950ee613274d4285da31d462688939 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 14 | mvs_a0a6157e3e914ba2b072de2dad5be83a | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 15 | mvs_8e325b03540b4dd091a265e841ddc775 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 2, "assistant": 3, "toolResult": 1} |
| m4 | 16 | mvs_09db81c2ec824305ba9966692e018295 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 17 | mvs_f107814272f645e097275099759b48a5 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 18 | mvs_462c866797e94490a0986e64133735c7 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 19 | mvs_ae2c64385e6d40cdb962ca9ae8766757 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 2 | mvs_d601063492074a3f8679b2ebe27b447f | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 20 | mvs_5075639ce8ce4b3fa464d7efc962e3b1 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 3 | mvs_5459aa0e4bd24090b1770fcaac8edba0 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 4 | mvs_11cb381e0bc24b0d9cd676761a8f06ff | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 5 | mvs_708bc99b1bcb463ea5692a1c2703da66 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 6 | mvs_39b94359d279438aac7d2082a9f3308a | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 7 | mvs_bec3667087ba43ffb40e07fbe094e1e2 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 8 | mvs_fed1a2c5995244cea40bad57cc384fff | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 9 | mvs_ccb7f69f8cef494dbbdcb2b41dcc347a | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
