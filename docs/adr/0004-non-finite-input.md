# ADR 0004 — NaN and infinite input: refuse where a function judges the matrix, propagate where it carries values

**Status**: Accepted (amended at 1.3.0, 1.3.1, 1.4.0, 1.4.1 and 1.5.2; each change names its release where it is made)
**Date**: 2026-10-03
**Version**: 1.2.12

## Context

[ADR 0001](0001-failure-vocabulary.md) settled *how* each function reports failure. It did not
say whether a NaN or an infinity in the input *is* a failure, so each function answered by
accident. hisab 3.3.3 found that `ganita_mat_svd` returned status 0 and the finite singular
values (2, 0) for [[NaN, 0], [0, 2]]
([`2026-10-03-mat-svd-accepts-non-finite-input`](../development/issues/archived/2026-10-03-mat-svd-accepts-non-finite-input.md)).
The audit that followed found the same defect across the rest of linalg
([`2026-10-03-linalg-non-finite-input`](../development/issues/archived/2026-10-03-linalg-non-finite-input.md)):
22 silent cases in eigen_sym, qr, least_squares, lu_solve, cholesky_solve, cholesky, det,
max_norm, eq and is_symmetric. Two mechanisms accounted for nearly all of them:

- **An infinity becomes the tolerance.** The relative thresholds are `LINALG_EPS` times the
  largest |a_ij|. One infinite entry makes every threshold +∞, every "is there anything left to
  do?" test fails at the first step, and the function returns its input as if it were already
  reduced: qr returned Q = I and R = A, and eigen_sym returned the raw diagonal.
- **An ordered comparison drops a NaN.** `f64_gt` and `f64_lt` are false against a NaN, so a NaN
  never wins a max and never fails a "greater than tolerance" test. eigen_sym never pivoted on
  one, max_norm dropped its row, and eq accepted everything under a NaN tolerance.

Where a function did refuse (lu, inv, the gaussian_elim cases), it was through the same accident:
an infinity reached the "singular pivot" test, which holds only while `LINALG_EPS > 0`.

## Decision

**Every function that judges a matrix refuses a NaN or infinite entry, in its own ADR 0001
failure shape, before it writes anything. Every function that only carries values propagates
them, as IEEE arithmetic does.**

| kind | functions | non-finite input |
|---|---|---|
| judges | `svd`, `singular_values` (1.3.1), `rank`, `condition`, `pseudo_inv`, `eigen_sym`, `qr`, `least_squares`, `lu`, `lu_solve`, `det`, `det_into` (1.3.1), `inv`, `inv_into` (1.3.0), `cholesky`, `cholesky_solve`, `gaussian_elim`, `eq`, `is_symmetric` | refused: −2, null, NaN, or 0 for `lu` / `cholesky` / `gaussian_elim` / `inv_into` and false for `eq` / `is_symmetric` |
| carries | `add`, `sub`, `scale`, `mul`, `neg`, `transpose`, `copy`, `row`, `col`, `set_row`, `set_col`, `submatrix`, `from`, `dot`, `trace`, `frobenius`, `max_norm` | propagated: a NaN gives NaN, an infinity gives the infinity IEEE gives |

- "Input" includes every operand a function reasons from: `b` for the solvers, the
  caller-supplied factors for `lu_solve` and `cholesky_solve`, and the tolerance for `eq`,
  `is_symmetric` and, from 1.3.1, `rank`. A tolerance must be finite and non-negative; −0.0 counts
  as zero. `rank` has refused a NaN or negative tolerance with −2 since 1.2.3, and refuses an
  infinite one from 1.3.1, where 1.2.13 had kept rank(A, +∞) = 0: the idiom
  `LINALG_EPS·frobenius(A)` overflows to +∞ for a full-rank matrix whose σ₁ is finite
  (0.75·DBL_MAX·I₂), and that call answered "rank 0".
- From 1.3.1 `LINALG_EPS` is an operand too, of every function that reads it: `lu` and through it
  `det`, `det_into`, `inv` and `inv_into`; `gaussian_elim`, `qr`, `least_squares`, `eigen_sym`,
  `pseudo_inv` and `condition`. It must be finite, ≥ 0 and < 1, and each of them refuses any other
  value at entry, in its own failure shape, before it writes or allocates. Through 1.3.0 a NaN or
  +∞ factor gave success-shaped wrong answers (qr: R = A and Q = I), and a NaN or negative one made
  a 1×1 `eigen_sym` write past its matrix. 0 stays valid: every test is then an exact-zero test.
- From 1.3.1 every judging function also refuses non-finite input before it allocates. Through
  1.3.0 `inv`, `pseudo_inv`, `rank` and `condition` took their working memory first, which the
  bump heap never gives back: 720, 1,120, 64 and 64 bytes for each refused 8×8.
- The test is one private helper, `_linalg_all_finite(p, n)`, on the exponent bits
  (`(x & 0x7FF0000000000000) == 0x7FF0000000000000`). It does not depend on how a target compares
  a NaN, which the x86 backend got wrong before cyrius 6.2.41.
- `max_norm` is a carrier, so it must not *drop* a NaN: a row holding a NaN now makes the result
  NaN rather than losing the row.
- In `eq` and `is_symmetric`, an infinity fails closed like a NaN. Two identical infinities used to
  compare equal only because |∞ − ∞| is NaN, which fails `diff > tol`.

## Consequences

- **Positive.** A success status means the factors and answers are about the matrix the caller
  passed, and a caller no longer needs its own scan. The `LINALG_EPS = 0` accident is gone, because no refusal depends
  on tolerance arithmetic any more.
- **Negative.** Each judging call pays one O(m·n) pass, against its own O(n³), or O(n²) for the
  solvers. A caller that relied on qr or eigen_sym "working" on infinite input now gets −2. That
  input never had a meaningful answer. For `lu_solve` and `cholesky_solve` the pass is of the
  solve's own order, and a held factor is scanned again on every call, with no validate-once
  entry point: about a fifth of a solve through 1.3.0 and about a third from 1.3.1 (31–36 % at
  n = 10 to 100), once the pointer walks of [ADR 0008](0008-hot-loops-walk-pointers.md) halved
  the solve. Both docs give the figure.
- **Neutral.** Two adjacent defects were fixed alongside: `lu_solve` now rejects a pivot index
  outside [0, n) and a non-square factor, both of which read out of bounds, and `frobenius` no
  longer overflows on finite entries above ~1.3e154. Finite input can still produce non-finite
  output where an intermediate overflows (qr near DBL_MAX); that is visible and stays a known gap.
  - *Closed at 1.3.0.* That gap was not always visible: between about 1.53·2^1022 and 1.66·2^1022
    qr returned Q = I and R = A, every entry finite, with status 0
    ([`2026-10-31-qr-householder-overflow-near-dbl-max`](../development/issues/archived/2026-10-31-qr-householder-overflow-near-dbl-max.md)).
    qr and least_squares now factor a copy scaled by 2^-64 once the largest entry passes 2^1000,
    and scale back. Finite input gives a non-finite output only where the EXACT result overflows:
    an R entry above DBL_MAX (|R_00| = ||a_0|| can reach sqrt(m)·DBL_MAX) is ±∞, as IEEE rounds
    it, and as `pseudo_inv` settled at 1.2.13.
  - *Closed further at 1.3.1.* The lu family, gaussian_elim, least_squares and eigen_sym follow qr:
    finite input gives a non-finite output only where the exact result overflows — except an
    inverse from a factor that never moved, which keeps 1.3.0's unwatched solve (an entry above
    DBL_MAX is ±∞ and can turn others in its column NaN: diag(2^-1000, 2^-1030) under the default
    `LINALG_EPS` gives [[2^1000, NaN], [0, +∞]]) — and what overflows even with the room below is
    refused rather than returned.
    - `lu` (and through it `det`, `det_into`, `inv`, `inv_into`) and `gaussian_elim` watch each
      elimination step. One that would overflow, and every later one, runs in a 2^-64 working
      scale; U comes back ±∞ only for an entry whose exact value is above DBL_MAX, and an
      elimination that did not overflow keeps 1.3.0's bits. One that overflows in the working
      scale too (growth 2^64 past the first overflow) is refused: `lu`, `inv_into` and
      `gaussian_elim` 0, `inv` null, `det` NaN. A pivot the move rounds to 0 is singular (`lu` 0,
      `det` 0.0). After a move `inv` and `inv_into` check every column before writing: one that
      overflows as 2^64·A^-1 is solved again in A's own scale, and one that overflows even there
      refuses the inverse (`inv` null, `inv_into` 0), though `lu` factors the matrix.
    - `gaussian_elim` and `least_squares` watch their back substitution the same way. A solution
      component whose exact value is above DBL_MAX is a signed infinity, never NaN; components
      solved before the first move keep their values, and those solved after it carry the move's
      rounding of what it takes into the subnormals. The refusal (`gaussian_elim` 0,
      `least_squares` −2) comes when the substitution, or gaussian_elim's b column, overflows even
      with the 2^64 of room: a component above about 2^1088 always does, and a strongly graded U
      can with x representable. Through 1.3.0, diag(1, 2^-30) with b = (1, 2^1000) gave
      x = (NaN, +∞) for (1, 2^1030).
    - `det` carries a separate exponent once a partial product leaves the normal range, so an
      intermediate product no longer turns a representable determinant into ±∞ or 0.0, and
      applies it inside the last product, which rounds once.
    - `eigen_sym` scales its working copy by an even power of two once the largest entry passes
      2^(1022 − ⌈log₂ n⌉), and scales the eigenvalues back. Through 1.3.0
      [[−1e308, 1e308], [1e308, 1e308]] gave NaN eigenvalues with status 1.
    - `qr` and `least_squares` also lift a matrix whose largest entry is below 2^-900 by 2^960;
      `least_squares` lifts b with it as far as 2^1000 allows, and Q^T·b's first n words again
      after the reflections.
    - `least_squares` refuses rank deficiency, exact or numerical at `LINALG_EPS`, with −2 before
      it writes `out_x`. Through 1.3.0 such a design returned 0 with a NaN, infinite or arbitrary x
      (A = 0 gave x = (NaN, +∞)).
    - Still open: `lu_solve` and `cholesky_solve` do not watch their substitutions. Their factor
      is in A's own scale, so near DBL_MAX a product u_ij·x_j can overflow although x is
      representable, and once one component is infinite, 0·∞ and ∞ − ∞ can turn others NaN, all
      with status 0. Both functions document it.
    - Also open, and against qr's rule above: the 1.3.1 audit report's whole-API differential,
      run after the repairs, found qr returning ±∞ in R where the exact entry is finite, for a
      matrix with an entry near DBL_MAX beside a column tiny against it. In the 2^-64 working
      scale that column has lost bits to underflow, and 1.3.1's column-relative skip test reflects
      it where 1.3.0 skipped it: [[−6.4e-308, 0], [−1.78e-301, DBL_MAX]] gives R_01 = −∞ for an
      exact R_01 of about −DBL_MAX·(1 − 6.5e-14), status 0. Not fixed in 1.3.1.
  - *Closed at 1.4.0* (roadmap G-9 to G-12). The rule holds without the exceptions above: finite
    input gives a non-finite output only where the exact result overflows, and never a NaN with a
    success status.
    - `lu_solve`, `cholesky_solve` and the inverse of a factor that never moved run their 1.3.0
      loops, with the same bits, until a row's result is not finite; the rest of the solve goes
      through a watched pass that solves that row again 2^-64 further down, keeps each component
      at the level it was solved at and scales each back once. A component above DBL_MAX is ±∞,
      correctly signed, and none is NaN: diag(2^-1000, 2^-1030) inverts to [[2^1000, 0], [0, +∞]].
      Past 32 levels (a component past about 2^3072) the solve is refused: `lu_solve` and
      `cholesky_solve` −2, `inv` null, `inv_into` 0 ([ADR 0001](0001-failure-vocabulary.md)'s
      1.4.0 amendment says what each writes first).
    - qr scales a matrix past 2^1000 by 2^-(E − 999), E the exponent of its largest entry (1 to 24
      binades, where 2^-64 took an entry below about 2^-958 into the subnormals), and skips only an
      exactly zero tail: [[−6.4e-308, 0], [−1.78e-301, DBL_MAX]] gives a finite R_01, and Q·R
      matches A to rounding. `least_squares` keeps the 2^-64 scale and its LINALG_EPS skip, which
      is its rank verdict.
    - What a move takes into the subnormals is still rounded there once, in the moved scale (an
      absolute error a large coefficient can amplify; roadmap G-18), and an inverse entry below
      2^-1022 carries subnormal rounding (G-10's output lift). Both are precision at the
      subnormal end, not non-finite output.
  - *Narrowed further at 1.4.1* (G-18, G-10's lift). Each row of a watched substitution is solved
    at its own scale, the lowest that holds it finite and loses nothing a lower one keeps, so a
    move no longer rounds away what a later row needs; gaussian_elim and least_squares share that
    pass and its 32 levels, so they no longer refuse a component between about 2^1088 and 2^3072
    (it is ±∞ above DBL_MAX, as from lu_solve); and an unmoved inverse's column with an entry
    below 2^-1022 is solved 2^64 up. What still rounds in the subnormals is listed in
    `state.md`'s Known gap 19: none of it is non-finite output.
  - *Repaired at 1.5.2.* The opposite failure: past a first overflow, that pass could return a
    finite component where the exact one is another number, or infinite, with a success status. A
    product whose two orders both left the range lost its term, and after 63 level changes no row
    came back down to a scale that held it. Both are closed, and a solve whose lost term lay past
    the 32 levels is now refused.

## Alternatives considered

**Propagate everywhere.** Rejected. Propagation needs the NaN to reach the output, and the
judging functions' thresholds and pivot searches are exactly where it does not: qr's skipped
reflector left R non-triangular with every visible entry finite, and least_squares fitted x from
a single row of A.

**Check the outputs instead of the inputs.** Rejected. The outputs were often entirely finite (the
dangerous case), and by then the out-params are already overwritten.

**Fix each mechanism where it bites** (NaN-aware maxima, a finite-threshold guard). Rejected as
the primary defence. It is scattered and fragile, as the `LINALG_EPS = 0` demonstration showed,
and every new comparison would need the same care. One scan at the boundary is auditable in one
line per function.

**`f64_lt(f64_abs(x), +inf) == 0`** as the test. Equivalent on current targets, but it leans on
NaN comparison semantics. The bit test does not.
