# `ganita_mat_cholesky_solve` allocates on every call, and `ganita_mat_cholesky` sums in another order than its Rust predecessor — open

**Status:** ✅ **RESOLVED in 1.3.0** (ask 1), **declined** (ask 2). Repro 1 → 0 (64 → 0 B per call).
1. `ganita_mat_cholesky_solve` solves in `out_x`, the "needs none" form the ask names. The forward pass reads `b[i]`
   and y₀..y_{i−1} before it writes yᵢ, so `out_x` may even be `b`. No new name and no scratch, bit-identical to 1.2.15
   (a 4,000-system differential, in place and out of place). It takes no memory, so −1 is no longer returned.
2. **ganita keeps one summation order.** `ganita_mat_cholesky` accumulates Σ L·L and subtracts it once, as LAPACK's
   `dpotf2` does (`ddot`, then one subtraction). Neither order is more accurate in general, and a `_seq` variant
   would be a second factor to test and maintain for one oracle's bits. pramana keeps its transcription of hisab 1.4.0's
   factor and converts the solve only, which is the fallback its ask names.
**Originally:** 🟡 OPEN — verified on ganita 1.2.15 (the cyrius 6.7.18 bundle, x86_64), 2026-11-15.
**Discovered:** 2026-11-15, by pramana's Rust → Cyrius port (M0 step 9, probe P5;
`pramana/docs/development/port-parity.md` §6.1).
**Reporter:** pramana 2.0.0 port (conversion ledger L4; `pramana/docs/development/pramana-port-plan.md` §10).
**Related:** the same family as `2026-11-11-mat-inv-allocates-per-call.md` and
`2026-11-11-mat-lu-solve-allocates-per-call.md`; cyrius S1
(`cyrius/docs/development/issues/2026-11-09-no-scoped-allocator-for-alloc.md`).
**Severity:** **Medium for statistics.** Nothing fails; memory grows with every solve, and the factor's bits differ
from hisab 1.4.0's.

## Summary

pramana factors and solves with Cholesky in its multivariate normal (every log-density), its ARIMA and its logistic
regression's Newton steps. Two things keep it from `ganita_mat_cholesky` / `ganita_mat_cholesky_solve`:

1. **`ganita_mat_cholesky_solve` allocates its forward-substitution scratch**, n words, on every call
   (`src/linalg.cyr:818`), and the bump heap never gets it back. A library that solves once per density evaluation
   leaks 8n bytes per call. The siblings `mat_inv` and `mat_lu_solve` have open issues for the same pattern; this is
   the third of the family.
2. **The factor's summation order differs from hisab 1.4.0's `cholesky`**, which pramana's frozen Rust oracle calls.
   ganita accumulates Σ L·L and subtracts the sum once; 1.4.0 subtracts each term in turn. On SPD matrices BᵀB + n·I
   for n = 2, 3, 4, 6, 8, 10 at 10 seeds:

   | Routine (against hisab 1.4.0) | Elements | Identical | 1 ulp | 2 ulp | 3–16 ulp | More | Max |
   |---|---|---|---|---|---|---|---|
   | `ganita_mat_cholesky` | 1,310 | 1,046 | 204 | 41 | 15 | 4 | 40 ulp |
   | `ganita_mat_cholesky_solve` (on ganita's L) | 330 | 231 | 46 | 29 | 23 | 1 | 18 ulp |

Neither order is wrong; both are backward stable. But a port whose parity rows are 1.4.0's bits can't use ganita's
factor.

## Reproduction

[`repros/2026-11-15-mat-cholesky-solve-allocates-and-sums-in-another-order.cyr`](../repros/2026-11-15-mat-cholesky-solve-allocates-and-sums-in-another-order.cyr),
from the repo root:

```sh
cyrius build docs/development/issues/repros/2026-11-15-mat-cholesky-solve-allocates-and-sums-in-another-order.cyr /tmp/cholsolve
/tmp/cholsolve; echo "exit=$?"
# ganita_mat_cholesky_solve, n = 8: 64 B of global heap per call, never returned
# exit=1
```

The order difference needs 1.4.0's values to show. pramana's probe reproduces it (`pramana/scripts/probes/p5_linalg.cyr`
against its Rust twin).

## Ask

1. **`ganita_mat_cholesky_solve_into(l, b, out_x, scratch)`**: the same algorithm and bits, with the n-word scratch
   from the caller (or solving in place in `out_x`, which needs none).
2. **Optionally, the term-by-term order** as an option of `ganita_mat_cholesky` (or a `_seq` variant), for ports that
   keep a Rust oracle's bits. If ganita keeps one order, pramana transcribes 1.4.0's and converts only the solve.

## Meanwhile

pramana transcribes hisab 1.4.0's `cholesky` and `cholesky_solve` into its `src/linalg.cyr` (ledger L4), marked
`UPSTREAM(L4)`, with caller scratch. It converts when an `_into` form ships, with its MVN, ARIMA and logistic rows
re-run.
