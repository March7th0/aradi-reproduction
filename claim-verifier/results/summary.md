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
| dsflash | 5 | 50 | 50 | 0 | 0 | 0 | 0.371094 | 7 | 0.08 | 28 |
| dspro | 5 | 50 | 45 | 5 | 0 | 2 | 0.293457 | 7 | 0.11 | 15 |
| m31flash | 5 | 50 | 47 | 3 | 0 | 6 | 0.337891 | 7 | -0.12 | 14 |
| m4 | 5 | 50 | 50 | 0 | 0 | 3 | 0.378906 | 7 | 0.02 | 16 |

Margin = claimed k minus the tightest k that would have been true. Negative means the claim was stronger than the truth and therefore refuted; zero means exactly tight; positive means supported but weaker than necessary.

## Pareto view of the four arms

Objectives: score (higher is better), refuted claims (lower is better), tight claims (SUPPORTED with margin 0, higher is better) and claims on an optimal din (higher is better). An arm is dominated when another arm is at least as good on all four and strictly better on at least one. With 5 samples per arm this is one observation, not a capability ranking.

| arm | score | refuted | tight | on optimal din | dominated by |
| --- | --- | --- | --- | --- | --- |
| dsflash | 0.371094 | 0 | 46 | 28 | none (on the frontier) |
| dspro | 0.293457 | 5 | 40 | 15 | dsflash, m4 |
| m31flash | 0.337891 | 3 | 44 | 14 | dsflash, m4 |
| m4 | 0.378906 | 0 | 49 | 16 | none (on the frontier) |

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

## Session audit

Model, provider and tool calls come from `results/session_audit.json`, which `tools/audit_sessions.py` derives from the sub-session logs (tool calls deduplicated by toolCallId).

| arm | sample | session | model | provider | tool calls | tools | roles |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dsflash | 1 | mvs_9175aaa9bf30452fb01ca006a195411c | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 2 | mvs_8729f719d6474f4694cb3c477af316ca | deepseek-flash | custom_provider:deepseek | 3 | read, run_code | {"user": 1, "assistant": 3, "toolResult": 2} |
| dsflash | 3 | mvs_e3df65adbf7f408595399f51e128f191 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 4 | mvs_9f2cf8807d0a4e89b8232c7b9ab68fe8 | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dsflash | 5 | mvs_c4f5960c2c9b4a5bbc4e5e4f622dbdfd | deepseek-flash | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 1 | mvs_ed274d1aa551493ebb713552596a5cd5 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 2 | mvs_e998bfbb442c48d08383a35dc4b28236 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 3 | mvs_ae6d6a0c4f5d4efc80cd692e9e45dfcc | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 4 | mvs_bb604f3dc3ac45ed85a23837f99bfa21 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| dspro | 5 | mvs_997f77feb2e54f15b76c1569718a0180 | deepseek-v4-pro | custom_provider:deepseek | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 1 | mvs_ccb4eed265714cdb86dc9dbda8091142 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 2 | mvs_1e34e24e38d842d7802a15c4d7c75404 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 3 | mvs_77cdf44a168848679f5a15f6262b3dbc | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 2, "assistant": 3, "toolResult": 1} |
| m31flash | 4 | mvs_edb9cdb86e8c42459456eccc3f3439f0 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m31flash | 5 | mvs_b3f02fa74d4e45369a633a6cb5ce7934 | MiniMax-M3.1-Flash | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 1 | mvs_19a0d640ccbf4887a22a10626582de99 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 2 | mvs_d601063492074a3f8679b2ebe27b447f | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 3 | mvs_5459aa0e4bd24090b1770fcaac8edba0 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 4 | mvs_11cb381e0bc24b0d9cd676761a8f06ff | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
| m4 | 5 | mvs_708bc99b1bcb463ea5692a1c2703da66 | MiniMax-M4 | minimax | 2 | read, run_code | {"user": 1, "assistant": 2, "toolResult": 1} |
