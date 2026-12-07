# `ganita_mat_inv` allocates on every call, so a per-particle, per-step 3×3 inverse leaks — open

**Status:** ✅ **RESOLVED in 1.3.0.** Repro 1 → 0 (switched to the new form, as it said it would be). New:
`ganita_mat_inv_into(m, out, scratch) → 1 / 0` and `ganita_mat_inv_scratch_bytes(n)`, 16 + 8·n·(n + 3): the LU factor
with its header, the pivots and two working vectors. The same algorithm and the same bits as `ganita_mat_inv`, which is
now `inv_into` plus two allocations; `out` may be `m` itself, and on 0 it is untouched. 1,000 calls on a 3×3 take 0
bytes. **Not taken: the hisab-compatible options** in the correction above. ganita keeps its relative pivot test and
its refusal of non-finite input (ADR 0004); the absolute 1e-12 test is the defect 1.2.4 fixed, and a NaN-filled
inverse is a wrong answer with a success status. pravash's 12 edge rows become the recorded divergence its correction
anticipates. `inv_into` joins `lu`, `cholesky` and `gaussian_elim` as a 1/0 status (ADR 0001, amended at 1.3.0).
**Originally:** 🟡 OPEN — verified on ganita 1.2.15 (the cyrius 6.7.18 bundle, x86_64), 2026-11-11.
**Discovered:** 2026-11-11, by pravash's Rust → Cyrius port (M0 step 9, probes 1 and 8).
**Reporter:** pravash 2.0.0 port (conversion ledger L7; `pravash/docs/development/pravash-port-plan.md` §8).
**Related:** cyrius S1 (`cyrius/docs/development/issues/2026-11-09-no-scoped-allocator-for-alloc.md`), which would
also contain it.
**Severity:** **Medium for particle methods.** Nothing fails; memory grows every step.

## Summary

SPH's MLS gradient correction inverts one 3×3 moment matrix per particle per step. `ganita_mat_inv` allocates the
LU copy, the pivot array and the result on every call: **248 B for a 3×3**, which is about 2.5 MB a step at 10⁴
particles, never returned.

**The result itself is exactly what pravash needs.** pravash's probe 8 compared `ganita_mat_inv` with hisab 1.4.0's
`matrix_inverse` (LU with partial pivoting, then a column solve), as its frozen Rust oracle calls it. The bits match
on **all 300** moment-shaped matrices, and the singular verdicts match too (2D SPH gives a singular 3×3). So the only
obstacle is the allocation.

## Reproduction

[`repros/2026-11-11-mat-inv-allocates-per-call.cyr`](../repros/2026-11-11-mat-inv-allocates-per-call.cyr), from the
repo root:

```sh
cyrius build docs/development/issues/repros/2026-11-11-mat-inv-allocates-per-call.cyr /tmp/matinv
/tmp/matinv; echo "exit=$?"
# ganita_mat_inv, 3x3: 248 B of global heap per call, never returned
# exit=1
```

## Ask

**`ganita_mat_inv_into(m, out, scratch) → 1 / 0`**: the same algorithm and the same bits, writing the inverse into
`out` (n × n) and using caller-provided scratch for the LU copy and the pivots, returning 0 for a singular matrix as
`mat_inv` returns 0 today.

Until then, pravash carries an allocation-free copy of `ganita_mat_inv`'s algorithm as a marked stand-in, so it keeps
these bits, and converts to `mat_inv_into` when it ships.

## Correction from the consumer (pravash M4 part d, 2026-11-12)

The last paragraph above is superseded. pravash's golden rows for the 3×3 inverse (60 rows from hisab 1.4.0's
`matrix_inverse`, which pravash's oracle calls) show that `ganita_mat_inv` is not the oracle's function at the edges.
It agrees on the 48 ordinary matrices and differs on 12:
- a uniformly tiny matrix (a 1e-13 diagonal) and a pivot of exactly 1e-12. hisab tests the pivot against an absolute
  1e-12; ganita scales its tolerance by the matrix;
- a matrix with 1e300 entries;
- all 9 matrices with a ±∞ or NaN entry. ganita refuses non-finite input; hisab returns the LU's arithmetic
  (NaN-filled where 0·∞ arises).

So pravash's stand-in is now a transcription of hisab 1.4.0's `matrix_inverse`, not of `ganita_mat_inv`. The ask
stands, with a choice for the conversion: an `into` form that can also apply hisab's absolute pivot test and
non-finite behaviour would keep pravash's rows; otherwise pravash adopts ganita's (better) behaviour as a recorded
divergence when it converts.
