# 0008 — Hot loops walk pointers after the shape checks, in the accessors' order

**Status**: Accepted
**Date**: 2026-12-07
**Version**: 1.3.1

## Context

`ganita_mat_get` and `ganita_mat_set` are the per-element accessors: each call re-reads the column
count from the header and recomputes the whole offset, `m + 16 + (r*cols + c)*8`, with no bounds
test (SECURITY.md). 1.2.4 found the multiply calling `get` twice per multiply-accumulate, rewrote
that one loop with raw row and column pointers (3.34× at 120×120), and confined the pointer form to
it on two premises, in its CHANGELOG: the multiply is "the only O(m·n·k) one", and "a per-element
saving nobody can measure is not worth an off-by-one that writes out of bounds". The 1.2.3
performance backlog had named eigen_sym's rotation loops beside the multiply's, with a hoisted row
base measured 2× to 3.7× faster; they stayed on the accessors, as did every other factor and solve
loop in `src/linalg.cyr`.

The [1.3.1 audit](../audit/2026-12-07-v1.3.1-audit.md) tested both premises (F045):
- **The first was false.** lu, cholesky, gaussian_elim, qr and eigen_sym are O(n³) loops as well,
  least_squares O(m·n²), and each paid an accessor call per element.
- **The saving is measurable.** lu at 40×40 took 472 µs through the accessors and about a fifth of
  that with hoisted pointers. The cost is the call, not the arithmetic: cycc saves rbx and r12–r15
  on entry to every fn, so the two-line `ganita_mat_get` compiles to about 40 instructions, and a
  pointer step to a few.
- **The compiler will not remove the call.** At cyrius 6.7.18 `#inline` refuses a fn that takes
  more than two parameters, and `ganita_mat_get` takes three. cyrius's open issue
  `2026-11-11-inline-refuses-small-numeric-helpers` asks for that limit to move.

The risk 1.2.4 named is real, but the accessors never guarded against it: they do not bounds-check
either. Through 1.3.0 `ganita_mat_lu` copied n² words into an `out_lu` it never measured and
eliminated in it through `ganita_mat_set`, so an undersized one was a heap overwrite returned as
success (F001, fixed in 1.3.1 by a shape check). What keeps a loop in bounds is the check before it.

## Decision

**The hot loops walk pointers, hoisted once per row or column, after every check of the function
that owns them, with the same f64 operations on the same words in the same order as the accessor
form** (1.3.1: F045 for the factor and solve loops, F020 for the whole-matrix walks).

- **Where.** The whole-matrix walks: `mat_new`'s fill, `from`, `add`, `sub`, `scale`, `transpose`,
  `copy`, `neg`, `submatrix`, `max_norm` and `is_symmetric`. The factor and solve loops: lu's core
  (and through it `det`, `det_into`, `inv` and `inv_into`), det's product of the diagonal, the
  solve `inv` and `inv_into` run on the factor, `lu_solve`, `cholesky`, `cholesky_solve`,
  `gaussian_elim`, the Householder step `qr` and `least_squares` share, with qr's Q update and
  transpose, and eigen_sym's rotation, pivot search, row-maximum repair and phase-2 scan.
- **After the checks.** Every walk stays inside a shape the function has already checked: it
  starts from a base computed once per row (or column), from the header or from that shape, and
  stops at an end computed once. The elimination and substitution loops run only after all of the
  function's shape, overlap, null and finiteness checks, and an out-param's shape is checked before
  anything is written to it, so the stride a walk uses is the `n·8` or `cols·8` that was checked.
- **Bit for bit.** The same operations, operands and order as the `get`/`set` form, so no result,
  status or allocation changes.
- **The accessors stay** where the access is not a loop along a row or a column: O(n) setup (the
  identity's diagonal, reading eigenvalues off), cold paths (the range guards, qr's column-relative
  branch), and the O(n²) passes beside an O(n³) one (least_squares' back substitution, the SVD's
  output copies, pseudo_inv's row scaling). `ganita_mat_get` and `ganita_mat_set` themselves stay
  public and unchecked by design: they are the accessors a caller's own loop calls. Whether they
  stay unchecked past v1.0 is not decided here; it is G-3 in the
  [roadmap](../development/roadmap.md).

The operative text is the POINTER POLICY comment in `src/matrix.cyr`; the factor and solve loops
point to it where they start. This supersedes 1.2.4's "deliberately confined to that one loop".

## Consequences

- **Positive.** The linalg rows of `tests/ganita.bcyr`, against the accessor form, best of 5
  interleaved runs on one core, two runs: lu 1.7–1.9× at 3×3 and 4.6–5.0× at 40×40; det and
  det_into 4.5–5.0× at 40×40; inv_into 3.0–3.4× at 40×40, inv 3.4× at 60×60; cholesky 3.2–3.4× at
  40×40; gaussian_elim 5.0–5.2× at 40×41; qr 3.4× at 40×40; least_squares 1.8–1.9× at 1000×3 and
  3.3–3.5× at 400×40; lu_solve 1.9–2.0× and cholesky_solve 2.0–2.2× at n = 40; eigen_sym 2.5× at
  n = 20 and 2.9–3.5× at n = 40. The whole-matrix walks at 100×100, against 1.3.0, best of 10:
  copy 2.9×, transpose 5.7×, submatrix 6.5×, max_norm 4.1×, is_symmetric 3.4× (copy and submatrix
  also skip the zero fill now). Rows of untouched code read 0.97× to 1.06×.
- **Negative.** Pointer arithmetic now sits in every factor and solve loop and every whole-matrix
  walk, where 1.2.4 had one kernel, each written out by hand in the accessor form's order. Their
  safety rests on the checks before them: a change that moves a walk ahead of a check, or takes a
  stride from a shape nothing checked, is an out-of-bounds access with no diagnostic. A change to
  an algorithm must keep the order, too, or its bits move.
- **The guards.** A differential of 148,147 calls against the accessor form (status, alloc_used()
  delta and every output word; in place and out of place; n up to 40, rectangles up to 44×8 and
  8×44) found 0 differences, and an independent ablation against 1.3.0 over about 1.98 million
  calls found the walks bit-identical, alloc_used() included. Five pinned hashes in
  `tests/ganita.tcyr` fold every status and output word of the lu family, gaussian_elim, cholesky,
  qr with least_squares, and eigen_sym over a seeded, well-scaled corpus. They were computed with
  the accessor-form library and are the same on x86_64 and aarch64, so a walk that moves a bit or
  takes a wrong stride moves a hash; the reviewers' 16 non-equivalent pointer-walk mutants all
  failed the suite.
- **Neutral.** With the solves about twice as fast, the finiteness scan `lu_solve` and
  `cholesky_solve` run over the held factor on every call grew from about a fifth of a solve to
  about a third (31–36 % at n = 10 to 100). Their docs say so, and the scan stays
  ([ADR 0004](0004-non-finite-input.md)). If cyrius comes to inline small helpers like the
  accessors, their cost shrinks; going back to them would be a new decision.

## Alternatives considered

- **Keep 1.2.4's rule.** Rejected: its first premise was false, and the cost it accepted is 4.6–5.0×
  on lu at 40×40.
- **Make the accessors free instead.** Not available at the pin: the call is the cost, and
  `#inline` refuses `ganita_mat_get`'s three parameters. ganita cannot ship on a compiler change,
  and the pointer form gives the same bits today.
- **Check bounds inside the walks.** Not taken: the checks before each walk already bound every
  index the walk forms, and a per-element branch is the cost the accessors were kept unchecked to
  avoid (`ganita_mat_get`'s doc: measurable per element, where a per-call check is not).
